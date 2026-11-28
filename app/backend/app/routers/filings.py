from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Filing, User
from ..schemas import FilingCreate, FilingDetail, FilingOut, StatusChange
from ..security import get_current_user
from ..services import STATUS_LABELS, create_filing, get_own_filing, move_filing

router = APIRouter(prefix="/filings", tags=["filings"])


@router.get("/statuses")
def statuses():
    return STATUS_LABELS


@router.post("", response_model=FilingDetail)
def create(body: FilingCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = create_filing(db, user, body.tax_year, body.plan, body.inputs.model_dump())
    db.commit()
    db.refresh(f)
    return f


@router.get("", response_model=list[FilingOut])
def list_mine(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Filing).where(Filing.user_id == user.id).order_by(Filing.created_at.desc())).all()


@router.get("/{filing_id}", response_model=FilingDetail)
def detail(filing_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_own_filing(db, user, filing_id)


@router.post("/{filing_id}/status", response_model=FilingDetail)
def customer_move(filing_id: str, body: StatusChange, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Customer actions: documents shared, approve summary, ask for changes, e-verified, cancel."""
    f = get_own_filing(db, user, filing_id)
    if body.status == "docs_pending":
        raise HTTPException(400, "Pay first. The filing moves on automatically after payment.")
    move_filing(db, f, body.status, user, body.note)
    db.commit()
    db.refresh(f)
    return f
