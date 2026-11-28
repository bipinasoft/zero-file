from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import EligibilityCheck, User
from ..schemas import EligibilityRequest
from ..security import get_optional_user
from ..tax import PLANS, EligibilityInput, TaxInput, check_eligibility, compare_regimes
from ..tax.rules import RULES

router = APIRouter(tags=["nil-check"])


@router.post("/nil-check")
def nil_check(body: EligibilityRequest, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    """Free, public check: must / should / optional + refund estimate. Saved only if logged in."""
    try:
        result = asdict(check_eligibility(EligibilityInput(**body.model_dump())))
    except ValueError as e:
        raise HTTPException(400, str(e))
    if user:
        db.add(EligibilityCheck(user_id=user.id, tax_year=body.tax_year, inputs=body.model_dump(), result=result))
        db.commit()
    return result


@router.post("/regime-compare")
def regime_compare(body: EligibilityRequest):
    fields = TaxInput.__dataclass_fields__
    return compare_regimes(TaxInput(**{k: v for k, v in body.model_dump().items() if k in fields}))


@router.get("/meta")
def meta():
    """Plans and tax years for the frontend."""
    return {
        "plans": list(PLANS.values()),
        "tax_years": [{"key": k, "label": f"{r.tax_year} ({r.assessment_year})", "verified": r.verified,
                       "due_dates": r.due_dates} for k, r in RULES.items()],
    }
