"""Request / response shapes (validated by Pydantic)."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PHONE_PATTERN = r"^[6-9]\d{9}$"


class OtpRequest(BaseModel):
    phone: str = Field(pattern=PHONE_PATTERN, description="10-digit Indian mobile number")


class OtpVerify(BaseModel):
    phone: str = Field(pattern=PHONE_PATTERN)
    code: str = Field(min_length=6, max_length=6)
    name: str | None = Field(default=None, max_length=120)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    phone: str
    name: str | None
    language: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    needs_consent: bool = True


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=200)
    language: str | None = Field(default=None, max_length=20)


class ConsentIn(BaseModel):
    purposes: list[Literal["tax_filing", "refund_tracking", "ca_sharing", "marketing"]]
    version: str = "v1"


class EligibilityRequest(BaseModel):
    tax_year: str = "2025-26"
    age: int = Field(default=30, ge=0, le=120)
    resident: bool = True
    salary_income: float = Field(default=0, ge=0)
    interest_income: float = Field(default=0, ge=0)
    savings_interest: float = Field(default=0, ge=0)
    house_property_income: float = 0
    business_income: float = Field(default=0, ge=0)
    is_presumptive_business: bool = False
    other_income: float = Field(default=0, ge=0)
    capital_gains: float = Field(default=0, ge=0)
    deductions_80c: float = Field(default=0, ge=0)
    deductions_80d: float = Field(default=0, ge=0)
    tds_paid: float = Field(default=0, ge=0)
    current_account_deposits: float = Field(default=0, ge=0)
    savings_deposits: float = Field(default=0, ge=0)
    foreign_travel_spend: float = Field(default=0, ge=0)
    electricity_spend: float = Field(default=0, ge=0)
    business_turnover: float = Field(default=0, ge=0)
    professional_receipts: float = Field(default=0, ge=0)
    has_foreign_assets: bool = False
    wants_loss_carry_forward: bool = False
    needs_income_proof: bool = False
    multiple_form16: bool = False
    house_properties: int = Field(default=0, ge=0, le=20)
    has_notice: bool = False


class FilingCreate(BaseModel):
    tax_year: str = "2025-26"
    plan: Literal["nil", "expert", "presumptive", "complex"] | None = None  # None = use suggested plan
    inputs: EligibilityRequest = Field(default_factory=EligibilityRequest)


class FilingEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    to_status: str
    from_status: str | None
    actor_role: str
    note: str | None
    created_at: datetime


class FilingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    tax_year: str
    itr_form: str
    plan: str
    plan_name: str
    price_inr: int
    triage: str
    status: str
    refund_estimate: int
    acknowledgement_no: str | None
    created_at: datetime
    updated_at: datetime


class FilingDetail(FilingOut):
    inputs: dict
    computation: dict
    events: list[FilingEventOut] = []


class StaffFilingOut(FilingOut):
    customer_name: str | None = None
    customer_phone: str = ""
    preparer_id: str | None = None
    ca_id: str | None = None


class StatusChange(BaseModel):
    status: str
    note: str | None = Field(default=None, max_length=2000)
    acknowledgement_no: str | None = Field(default=None, max_length=30)


class CaRequestIn(BaseModel):
    topic: str = Field(min_length=2, max_length=80)
    note: str | None = Field(default=None, max_length=2000)
    preferred_time: str | None = Field(default=None, max_length=60)
    filing_id: str | None = None


class CaRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    topic: str
    note: str | None
    preferred_time: str | None
    status: str
    language: str
    created_at: datetime


class PaymentOrderIn(BaseModel):
    filing_id: str


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    filing_id: str
    amount_inr: int
    provider: str
    provider_order_id: str | None
    status: str
    razorpay_key_id: str | None = None


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = None
    language: str = "English"

    @field_validator("message")
    @classmethod
    def strip(cls, v: str) -> str:
        return v.strip()


class ChatOut(BaseModel):
    reply: str
    conversation_id: str
    pending_actions: list[dict[str, Any]] = []
    tool_calls: list[dict[str, Any]] = []
    engine: str


class ConfirmIn(BaseModel):
    action: dict[str, Any]
