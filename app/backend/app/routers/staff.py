"""Staff console API for preparers and CAs."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import CaRequest, Filing, User
from ..pii import mask_phone
from ..schemas import FilingDetail, StaffFilingOut, StatusChange
from ..security import require_staff
from ..services import audit, move_filing

router = APIRouter(prefix="/staff", tags=["staff"])
OPEN_STATUSES = ["docs_pending", "in_preparation", "ca_review", "awaiting_approval", "ready_to_file", "filed",
                 "e_verified", "refund_tracking"]


def _out(f: Filing) -> StaffFilingOut:
    o = StaffFilingOut.model_validate(f)
    o.customer_name = f.user.name
    o.customer_phone = mask_phone(f.user.phone)
    o.preparer_id, o.ca_id = f.preparer_id, f.ca_id
    return o


@router.get("/queue", response_model=list[StaffFilingOut])
def queue(status: str | None = None, triage: str | None = None, mine: bool = False,
          staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    q = select(Filing).where(Filing.status.in_([status] if status else OPEN_STATUSES))
    if triage:
        q = q.where(Filing.triage == triage)
    if mine:
        q = q.where((Filing.preparer_id == staff.id) | (Filing.ca_id == staff.id))
    if staff.role == "ca" and not status:
        q = q.order_by((Filing.status == "ca_review").desc(), Filing.created_at)
    else:
        q = q.order_by(Filing.created_at)
    return [_out(f) for f in db.scalars(q.limit(200)).all()]


@router.get("/filings/{filing_id}", response_model=FilingDetail)
def filing_detail(filing_id: str, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    f = db.get(Filing, filing_id)
    if not f:
        raise HTTPException(404, "Filing not found")
    audit(db, staff, "staff.view_filing", "filing", f.id)  # every look at customer data is logged
    db.commit()
    return f


@router.post("/filings/{filing_id}/assign", response_model=StaffFilingOut)
def assign_to_me(filing_id: str, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    f = db.get(Filing, filing_id)
    if not f:
        raise HTTPException(404, "Filing not found")
    if staff.role in ("ca", "admin"):
        f.ca_id = staff.id
    else:
        f.preparer_id = staff.id
    audit(db, staff, "staff.assign", "filing", f.id, role=staff.role)
    db.commit()
    return _out(f)


@router.post("/filings/{filing_id}/status", response_model=StaffFilingOut)
def staff_move(filing_id: str, body: StatusChange, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    f = db.get(Filing, filing_id)
    if not f:
        raise HTTPException(404, "Filing not found")
    if body.status == "filed":
        if not body.acknowledgement_no:
            raise HTTPException(400, "Enter the ITR acknowledgement number to mark as filed.")
        f.acknowledgement_no = body.acknowledgement_no
    move_filing(db, f, body.status, staff, body.note, as_staff=True)
    db.commit()
    return _out(f)


@router.get("/ca-requests")
def ca_requests(staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    rows = db.scalars(select(CaRequest).where(CaRequest.status.in_(["requested", "scheduled"]))
                      .order_by(CaRequest.created_at)).all()
    out = []
    for r in rows:
        u = db.get(User, r.user_id)
        out.append({"id": r.id, "topic": r.topic, "note": r.note, "preferred_time": r.preferred_time,
                    "language": r.language, "status": r.status, "created_at": r.created_at,
                    "customer_name": u.name if u else None, "customer_phone": mask_phone(u.phone if u else "")})
    return out


@router.post("/ca-requests/{req_id}/status")
def ca_request_status(req_id: str, body: StatusChange, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    r = db.get(CaRequest, req_id)
    if not r:
        raise HTTPException(404, "Request not found")
    if body.status not in ("scheduled", "done", "cancelled"):
        raise HTTPException(400, "Status must be scheduled, done or cancelled.")
    r.status, r.ca_id = body.status, staff.id
    audit(db, staff, "ca_request.status", "ca_request", r.id, to=body.status)
    db.commit()
    return {"ok": True, "status": r.status}
