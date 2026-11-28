"""Database tables. Postgres in production; SQLite also works for quick tests.

Privacy by design: there is NO column for e-filing passwords or OTP values, and no full Aadhaar.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

JsonType = JSON().with_variant(JSONB(), "postgresql")


def _uuid() -> str:
    return str(uuid.uuid4())


def now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    phone: Mapped[str] = mapped_column(String(15), unique=True, index=True)
    name: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(200))
    language: Mapped[str] = mapped_column(String(20), default="English")
    role: Mapped[str] = mapped_column(String(20), default="customer")  # customer | preparer | ca | admin
    pan_masked: Mapped[str | None] = mapped_column(String(10))           # e.g. ABCDE****F (full PAN only via ERI later)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    filings: Mapped[list["Filing"]] = relationship(back_populates="user", foreign_keys="Filing.user_id")


class OtpCode(Base):
    __tablename__ = "otp_codes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    phone: Mapped[str] = mapped_column(String(15), index=True)
    code_hash: Mapped[str] = mapped_column(String(128))   # only a hash, never the code
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Consent(Base):
    __tablename__ = "consents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    purpose: Mapped[str] = mapped_column(String(50))    # tax_filing | refund_tracking | marketing | ca_sharing
    version: Mapped[str] = mapped_column(String(20), default="v1")
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class EligibilityCheck(Base):
    __tablename__ = "eligibility_checks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True)
    tax_year: Mapped[str] = mapped_column(String(10))
    inputs: Mapped[dict] = mapped_column(JsonType)
    result: Mapped[dict] = mapped_column(JsonType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Filing(Base):
    __tablename__ = "filings"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    tax_year: Mapped[str] = mapped_column(String(10))
    itr_form: Mapped[str] = mapped_column(String(10), default="ITR-1")
    plan: Mapped[str] = mapped_column(String(20), default="nil")
    plan_name: Mapped[str] = mapped_column(String(80), default="Nil / Refund Return")
    price_inr: Mapped[int] = mapped_column(Integer, default=99)
    triage: Mapped[str] = mapped_column(String(10), default="green")
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)
    inputs: Mapped[dict] = mapped_column(JsonType, default=dict)
    computation: Mapped[dict] = mapped_column(JsonType, default=dict)
    refund_estimate: Mapped[int] = mapped_column(Integer, default=0)
    acknowledgement_no: Mapped[str | None] = mapped_column(String(30))
    preparer_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    ca_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)

    user: Mapped[User] = relationship(back_populates="filings", foreign_keys=[user_id])
    events: Mapped[list["FilingEvent"]] = relationship(back_populates="filing", order_by="FilingEvent.created_at")


class FilingEvent(Base):
    __tablename__ = "filing_events"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    filing_id: Mapped[str] = mapped_column(ForeignKey("filings.id"), index=True)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    actor_role: Mapped[str] = mapped_column(String(20), default="system")
    from_status: Mapped[str | None] = mapped_column(String(30))
    to_status: Mapped[str] = mapped_column(String(30))
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    filing: Mapped[Filing] = relationship(back_populates="events")


class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    filing_id: Mapped[str] = mapped_column(ForeignKey("filings.id"), index=True)
    amount_inr: Mapped[int] = mapped_column(Integer)
    provider: Mapped[str] = mapped_column(String(20), default="dev")   # dev | razorpay
    provider_order_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    provider_payment_id: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="created")  # created | paid | failed | refunded
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class CaRequest(Base):
    __tablename__ = "ca_requests"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    filing_id: Mapped[str | None] = mapped_column(ForeignKey("filings.id"))
    topic: Mapped[str] = mapped_column(String(80))
    note: Mapped[str | None] = mapped_column(Text)
    preferred_time: Mapped[str | None] = mapped_column(String(60))
    language: Mapped[str] = mapped_column(String(20), default="English")
    status: Mapped[str] = mapped_column(String(20), default="requested")  # requested | scheduled | done | cancelled
    ca_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AgentConversation(Base):
    __tablename__ = "agent_conversations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True)
    history: Mapped[list] = mapped_column(JsonType, default=list)   # PII-masked messages + tool calls
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_id: Mapped[str | None] = mapped_column(String(36), index=True)
    action: Mapped[str] = mapped_column(String(60))
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str | None] = mapped_column(String(36))
    detail: Mapped[dict] = mapped_column(JsonType, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
