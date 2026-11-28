"""Payments. Dev mode simulates payment; with Razorpay keys it creates real orders."""
import hashlib
import hmac
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import Filing, Payment, User
from ..schemas import PaymentOrderIn, PaymentOut
from ..security import get_current_user
from ..services import get_own_filing, move_filing

router = APIRouter(prefix="/payments", tags=["payments"])
settings = get_settings()


def _mark_paid(db: Session, payment: Payment, provider_payment_id: str | None = None):
    if payment.status == "paid":  # idempotent: webhooks may arrive twice
        return
    payment.status = "paid"
    payment.provider_payment_id = provider_payment_id
    filing = db.get(Filing, payment.filing_id)
    if filing and filing.status == "draft":
        move_filing(db, filing, "docs_pending", None, f"Payment of ₹{payment.amount_inr} received", system=True)


@router.post("/order", response_model=PaymentOut)
def create_order(body: PaymentOrderIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    filing = get_own_filing(db, user, body.filing_id)
    if filing.status != "draft":
        raise HTTPException(400, "This filing is already paid.")
    if settings.razorpay_key_id and settings.razorpay_key_secret:
        import razorpay  # optional dependency
        client = razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))
        order = client.order.create({"amount": filing.price_inr * 100, "currency": "INR", "receipt": filing.id[:40]})
        p = Payment(filing_id=filing.id, amount_inr=filing.price_inr, provider="razorpay", provider_order_id=order["id"])
    else:
        p = Payment(filing_id=filing.id, amount_inr=filing.price_inr, provider="dev",
                    provider_order_id=f"dev_{uuid.uuid4().hex[:16]}")
    db.add(p)
    db.commit()
    out = PaymentOut.model_validate(p)
    out.razorpay_key_id = settings.razorpay_key_id or None
    return out


@router.post("/{payment_id}/dev-confirm", response_model=PaymentOut)
def dev_confirm(payment_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Development only: pretend the UPI payment succeeded."""
    p = db.get(Payment, payment_id)
    if not p or p.provider != "dev":
        raise HTTPException(404, "Payment not found")
    get_own_filing(db, user, p.filing_id)
    _mark_paid(db, p, "dev_payment")
    db.commit()
    return p


@router.post("/razorpay/webhook")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    expected = hmac.new(settings.razorpay_webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    if not settings.razorpay_webhook_secret or not hmac.compare_digest(expected, signature):
        raise HTTPException(400, "Bad signature")
    event = json.loads(body)
    if event.get("event") in ("payment.captured", "order.paid"):
        entity = event["payload"]["payment"]["entity"]
        p = db.scalar(select(Payment).where(Payment.provider_order_id == entity.get("order_id")))
        if p:
            _mark_paid(db, p, entity.get("id"))
            db.commit()
    return {"ok": True}
