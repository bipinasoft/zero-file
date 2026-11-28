from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import CaRequest, User
from ..schemas import CaRequestIn, CaRequestOut
from ..security import get_current_user
from ..services import get_own_filing

router = APIRouter(prefix="/ca-requests", tags=["ca-help"])

TOPICS = ["Regime choice (old vs new)", "Capital gains", "Freelance / gig income", "Income-tax notice",
          "Refund not received", "Belated / revised return", "Something else"]


@router.get("/topics")
def topics():
    return TOPICS


@router.post("", response_model=CaRequestOut)
def create(body: CaRequestIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.filing_id:
        get_own_filing(db, user, body.filing_id)
    r = CaRequest(user_id=user.id, topic=body.topic, note=body.note, preferred_time=body.preferred_time,
                  filing_id=body.filing_id, language=user.language)
    db.add(r)
    db.commit()
    return r


@router.get("", response_model=list[CaRequestOut])
def mine(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(CaRequest).where(CaRequest.user_id == user.id).order_by(CaRequest.created_at.desc())).all()
