"""Phone-OTP login, JWT tokens and role checks."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .models import OtpCode, User

settings = get_settings()
bearer = HTTPBearer(auto_error=False)
DEV_OTP = "123456"
STAFF_ROLES = {"preparer", "ca", "admin"}


def _hash(phone: str, code: str) -> str:
    return hmac.new(settings.jwt_secret.encode(), f"{phone}:{code}".encode(), hashlib.sha256).hexdigest()


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def issue_otp(db: Session, phone: str) -> str:
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    recent = db.scalar(select(func.count()).select_from(OtpCode).where(OtpCode.phone == phone, OtpCode.created_at >= since))
    if recent and recent >= settings.otp_max_per_hour:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many OTP requests. Try again in an hour.")
    code = DEV_OTP if settings.otp_dev_mode else f"{secrets.randbelow(1_000_000):06d}"
    db.add(OtpCode(phone=phone, code_hash=_hash(phone, code),
                   expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.otp_ttl_minutes)))
    db.commit()
    # Phase 2: send `code` by SMS (MSG91 / Twilio) here. Never log it.
    return code


def verify_otp(db: Session, phone: str, code: str) -> bool:
    otp = db.scalar(select(OtpCode).where(OtpCode.phone == phone, OtpCode.used.is_(False))
                    .order_by(OtpCode.created_at.desc()).limit(1))
    if not otp or _aware(otp.expires_at) < datetime.now(timezone.utc) or otp.attempts >= 5:
        return False
    otp.attempts += 1
    ok = hmac.compare_digest(otp.code_hash, _hash(phone, code))
    if ok:
        otp.used = True
    db.commit()
    return ok


def create_token(user: User) -> str:
    payload = {"sub": user.id, "role": user.role,
               "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_minutes)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def _user_from_token(token: str, db: Session) -> User | None:
    try:
        data = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    user = db.get(User, data.get("sub"))
    return user if user and user.is_active else None


def get_current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    user = _user_from_token(cred.credentials, db) if cred else None
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Please log in again.")
    return user


def get_optional_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User | None:
    return _user_from_token(cred.credentials, db) if cred else None


def require_staff(user: User = Depends(get_current_user)) -> User:
    if user.role not in STAFF_ROLES:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Staff only.")
    return user
