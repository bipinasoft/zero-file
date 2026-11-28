from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import Consent, User
from ..schemas import ConsentIn, OtpRequest, OtpVerify, ProfileUpdate, TokenOut, UserOut
from ..security import create_token, get_current_user, issue_otp, verify_otp
from ..services import audit

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()
REQUIRED_CONSENTS = {"tax_filing", "refund_tracking"}


def _needs_consent(db: Session, user: User) -> bool:
    have = set(db.scalars(select(Consent.purpose).where(Consent.user_id == user.id, Consent.revoked_at.is_(None))).all())
    return not REQUIRED_CONSENTS.issubset(have)


@router.post("/otp/request")
def request_otp(body: OtpRequest, db: Session = Depends(get_db)):
    code = issue_otp(db, body.phone)
    out = {"sent": True, "expires_in_minutes": settings.otp_ttl_minutes}
    if settings.otp_dev_mode:
        out["dev_code"] = code  # only in development
    return out


@router.post("/otp/verify", response_model=TokenOut)
def verify(body: OtpVerify, db: Session = Depends(get_db)):
    if not verify_otp(db, body.phone, body.code):
        raise HTTPException(400, "Wrong or expired OTP.")
    user = db.scalar(select(User).where(User.phone == body.phone))
    if not user:
        user = User(phone=body.phone, name=body.name)
        db.add(user)
        db.flush()
        audit(db, user, "user.signup", "user", user.id)
    elif body.name and not user.name:
        user.name = body.name
    db.commit()
    return TokenOut(access_token=create_token(user), user=UserOut.model_validate(user),
                    needs_consent=_needs_consent(db, user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(body: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(user, k, v)
    db.commit()
    return user


@router.post("/consent")
def give_consent(body: ConsentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for p in set(body.purposes):
        db.add(Consent(user_id=user.id, purpose=p, version=body.version))
    audit(db, user, "consent.grant", "user", user.id, purposes=sorted(set(body.purposes)), version=body.version)
    db.commit()
    return {"ok": True, "needs_consent": _needs_consent(db, user)}


@router.get("/consent")
def list_consent(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Consent).where(Consent.user_id == user.id)).all()
    return [{"purpose": c.purpose, "version": c.version, "granted_at": c.granted_at, "revoked_at": c.revoked_at} for c in rows]


@router.delete("/consent/{purpose}")
def revoke_consent(purpose: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for c in db.scalars(select(Consent).where(Consent.user_id == user.id, Consent.purpose == purpose,
                                              Consent.revoked_at.is_(None))).all():
        c.revoked_at = datetime.now(timezone.utc)
    audit(db, user, "consent.revoke", "user", user.id, purpose=purpose)
    db.commit()
    return {"ok": True}
