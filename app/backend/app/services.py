"""Business logic shared by the API routers and the AI agent."""
from dataclasses import asdict

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AuditLog, CaRequest, Filing, FilingEvent, User
from .tax import PLANS, EligibilityInput, check_eligibility

# ---------------------------------------------------------------- filing state machine
STATUS_LABELS = {
    "draft": "Draft – choose plan & pay",
    "docs_pending": "Waiting for your documents",
    "in_preparation": "Expert is preparing your return",
    "ca_review": "CA is reviewing",
    "awaiting_approval": "Please check & approve the summary",
    "ready_to_file": "Approved – filing with the tax department",
    "filed": "Filed – please e-verify within 30 days",
    "e_verified": "E-verified",
    "refund_tracking": "Tracking your refund",
    "closed": "Completed",
    "cancelled": "Cancelled",
}

CUSTOMER_MOVES = {
    ("draft", "docs_pending"),          # after payment
    ("draft", "cancelled"),
    ("docs_pending", "in_preparation"),  # "I've shared my documents"
    ("awaiting_approval", "ready_to_file"),
    ("awaiting_approval", "in_preparation"),  # asks for changes
    ("filed", "e_verified"),
}
STAFF_MOVES = {
    ("docs_pending", "in_preparation"),
    ("in_preparation", "ca_review"),
    ("in_preparation", "awaiting_approval"),
    ("ca_review", "awaiting_approval"),
    ("ca_review", "in_preparation"),
    ("ready_to_file", "filed"),
    ("filed", "e_verified"),
    ("e_verified", "refund_tracking"),
    ("e_verified", "closed"),
    ("refund_tracking", "closed"),
}


def audit(db: Session, actor: User | None, action: str, entity: str, entity_id: str | None, **detail):
    db.add(AuditLog(actor_id=actor.id if actor else None, action=action, entity=entity, entity_id=entity_id, detail=detail))


def move_filing(db: Session, filing: Filing, to_status: str, actor: User | None, note: str | None = None,
                as_staff: bool = False, system: bool = False) -> Filing:
    frm = filing.status
    if not system:
        allowed = STAFF_MOVES if as_staff else CUSTOMER_MOVES
        if (frm, to_status) not in allowed:
            raise HTTPException(400, f"Can't move from '{frm}' to '{to_status}'.")
        if as_staff and frm == "in_preparation" and to_status == "awaiting_approval" and filing.triage != "green":
            raise HTTPException(400, "Amber/red cases must go through CA review first.")
        if as_staff and frm == "ca_review" and to_status == "awaiting_approval" and actor.role not in ("ca", "admin"):
            raise HTTPException(403, "Only a CA can sign off a review.")
    filing.status = to_status
    db.add(FilingEvent(filing_id=filing.id, actor_id=actor.id if actor else None,
                       actor_role="system" if system else (actor.role if actor else "system"),
                       from_status=frm, to_status=to_status, note=note))
    audit(db, actor, "filing.status", "filing", filing.id, frm=frm, to=to_status)
    return filing


def create_filing(db: Session, user: User, tax_year: str, plan: str | None, inputs: dict) -> Filing:
    inputs = {**inputs, "tax_year": tax_year}
    allowed = set(EligibilityInput.__dataclass_fields__)
    result = check_eligibility(EligibilityInput(**{k: v for k, v in inputs.items() if k in allowed}))
    chosen = PLANS[plan] if plan else result.plan
    # Never let a customer pick a cheaper plan than the case needs
    if PLANS[chosen["code"]]["price_inr"] < result.plan["price_inr"]:
        chosen = result.plan
    filing = Filing(
        user_id=user.id, tax_year=tax_year, itr_form=result.itr_form, plan=chosen["code"],
        plan_name=chosen["name"], price_inr=chosen["price_inr"], triage=result.triage,
        inputs=inputs, computation=asdict(result), refund_estimate=int(result.refund_estimate),
    )
    db.add(filing)
    db.flush()
    db.add(FilingEvent(filing_id=filing.id, actor_id=user.id, actor_role=user.role, from_status=None,
                       to_status="draft", note=f"Created with plan {chosen['name']}"))
    return filing


def get_own_filing(db: Session, user: User, filing_id: str) -> Filing:
    f = db.get(Filing, filing_id)
    if not f or f.user_id != user.id:
        raise HTTPException(404, "Filing not found")
    return f


# ---------------------------------------------------------------- services for the AI agent
class DbAgentServices:
    def __init__(self, db: Session):
        self.db = db

    def list_filings(self, user_id):
        rows = self.db.scalars(select(Filing).where(Filing.user_id == user_id).order_by(Filing.created_at.desc())).all()
        return [{"id": f.id, "tax_year": f.tax_year, "itr_form": f.itr_form, "plan": f.plan_name,
                 "status": f.status, "status_label": STATUS_LABELS.get(f.status, f.status),
                 "refund_estimate": f.refund_estimate} for f in rows]

    def start_filing(self, user_id, plan, tax_year, inputs):
        user = self.db.get(User, user_id)
        f = create_filing(self.db, user, tax_year, plan if plan in PLANS else None, inputs or {})
        self.db.commit()
        return {"id": f.id, "tax_year": f.tax_year, "itr_form": f.itr_form, "status": f.status,
                "plan_name": f.plan_name, "price_inr": f.price_inr}

    def request_ca_help(self, user_id, topic, note):
        user = self.db.get(User, user_id)
        r = CaRequest(user_id=user_id, topic=topic[:80], note=(note or "")[:2000], language=user.language)
        self.db.add(r)
        self.db.commit()
        return {"id": r.id, "status": r.status}
