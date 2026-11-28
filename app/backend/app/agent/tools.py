"""Tools the agent can call. Read-only tools run directly; tools that change data need user confirmation."""
from dataclasses import fields
from typing import Any, Callable, Protocol

from ..tax import EligibilityInput, TaxInput, compare_regimes, eligibility_dict


class AgentServices(Protocol):
    """What the agent may do in the app. The API supplies a database-backed version."""
    def list_filings(self, user_id: str | None) -> list[dict]: ...
    def start_filing(self, user_id: str | None, plan: str, tax_year: str, inputs: dict) -> dict: ...
    def request_ca_help(self, user_id: str | None, topic: str, note: str) -> dict: ...


GLOSSARY = {
    "ais": "AIS (Annual Information Statement) is the tax department's record of your income: salary, interest, dividends and large spends. We match your return against it.",
    "26as": "Form 26AS shows the tax deducted (TDS) or collected (TCS) against your PAN and the taxes you paid.",
    "tds": "TDS (Tax Deducted at Source) is tax your employer, bank or client has already cut and paid to the government for you. Extra TDS comes back as a refund when you file.",
    "87a": "Section 87A rebate: under the new regime, residents with taxable income up to ₹12 lakh pay zero tax (FY 2025-26).",
    "nil return": "A nil return is an ITR where your tax payable is zero. It's still valuable for refunds, loans and visas.",
    "e-verify": "After filing you must e-verify within 30 days (Aadhaar OTP on the portal, net banking, or a signed ITR-V by post). Otherwise the return isn't valid.",
    "new regime": "The new tax regime has lower rates and a ₹75,000 standard deduction, but most deductions like 80C are not allowed. It's the default.",
    "old regime": "The old regime allows deductions such as 80C (₹1.5 lakh), 80D and HRA, but has higher rates.",
    "itr-1": "ITR-1 (Sahaj) is for residents with income up to ₹50 lakh from salary/pension, up to two houses and interest.",
    "itr-4": "ITR-4 (Sugam) is for presumptive business or professional income (sections 44AD / 44ADA), for example small shops, freelancers and gig workers.",
    "belated return": "A belated return is filed after the due date (for AY 2026-27 up to 31 December 2026). A late fee of up to ₹1,000 applies if income is up to ₹5 lakh, ₹5,000 above that.",
    "refund": "If more tax was deducted than you owe, the tax department pays the difference into your pre-validated bank account after processing your return.",
}

_EL_FIELDS = {f.name for f in fields(EligibilityInput)}
_TAX_FIELDS = {f.name for f in fields(TaxInput)}

_INCOME_PROPS = {
    "tax_year": {"type": "string", "description": "e.g. 2025-26", "default": "2025-26"},
    "age": {"type": "integer"},
    "resident": {"type": "boolean"},
    "salary_income": {"type": "number", "description": "Yearly gross salary or pension in ₹"},
    "interest_income": {"type": "number", "description": "Savings + FD interest in ₹"},
    "savings_interest": {"type": "number"},
    "house_property_income": {"type": "number"},
    "business_income": {"type": "number", "description": "Presumptive profit in ₹"},
    "is_presumptive_business": {"type": "boolean"},
    "other_income": {"type": "number"},
    "capital_gains": {"type": "number"},
    "deductions_80c": {"type": "number"},
    "deductions_80d": {"type": "number"},
    "tds_paid": {"type": "number", "description": "TDS + TCS already deducted in ₹"},
}

TOOL_SPECS = [
    {
        "name": "check_eligibility",
        "description": "Decide if the user must/should file, the tax payable, the refund estimate, the ITR form and the suggested plan.",
        "input_schema": {"type": "object", "properties": {
            **_INCOME_PROPS,
            "foreign_travel_spend": {"type": "number"},
            "electricity_spend": {"type": "number"},
            "current_account_deposits": {"type": "number"},
            "savings_deposits": {"type": "number"},
            "has_foreign_assets": {"type": "boolean"},
            "needs_income_proof": {"type": "boolean"},
            "multiple_form16": {"type": "boolean"},
        }},
    },
    {
        "name": "compare_regimes",
        "description": "Compare tax under the new and old regime for the given income and deductions.",
        "input_schema": {"type": "object", "properties": _INCOME_PROPS},
    },
    {
        "name": "explain_term",
        "description": "Explain a tax term in simple words (AIS, 26AS, TDS, 87A, nil return, e-verify, ITR-1, ITR-4, refund, belated return, old/new regime).",
        "input_schema": {"type": "object", "properties": {"term": {"type": "string"}}, "required": ["term"]},
    },
    {
        "name": "list_my_filings",
        "description": "List the signed-in user's filings and their current status.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "start_filing",
        "description": "Create a draft filing for the user with a plan (nil, expert, presumptive, complex). Needs user confirmation.",
        "input_schema": {"type": "object", "properties": {
            "plan": {"type": "string", "enum": ["nil", "expert", "presumptive", "complex"]},
            "tax_year": {"type": "string", "default": "2025-26"},
            "inputs": {"type": "object", "description": "Income details collected so far"},
            "confirmed": {"type": "boolean", "default": False},
        }, "required": ["plan"]},
    },
    {
        "name": "request_ca_help",
        "description": "Book a call-back from a Chartered Accountant. Needs user confirmation.",
        "input_schema": {"type": "object", "properties": {
            "topic": {"type": "string", "description": "e.g. capital gains, notice, regime choice"},
            "note": {"type": "string"},
            "confirmed": {"type": "boolean", "default": False},
        }, "required": ["topic"]},
    },
]

CONFIRM_REQUIRED = {"start_filing", "request_ca_help"}


def _clean(args: dict, allowed: set) -> dict:
    out = {}
    for k, v in (args or {}).items():
        if k in allowed and v is not None:
            out[k] = v
    return out


def run_tool(name: str, args: dict, user_id: str | None, services: AgentServices | None) -> dict[str, Any]:
    args = args or {}
    if name == "check_eligibility":
        return eligibility_dict(EligibilityInput(**_clean(args, _EL_FIELDS)))
    if name == "compare_regimes":
        return compare_regimes(TaxInput(**_clean(args, _TAX_FIELDS)))
    if name == "explain_term":
        term = str(args.get("term", "")).lower().strip()
        for key, text in GLOSSARY.items():
            if key in term or term in key:
                return {"term": key, "explanation": text}
        return {"term": term, "explanation": None, "note": "Not in the glossary; explain briefly and suggest a CA if needed."}

    if name in CONFIRM_REQUIRED and not args.get("confirmed"):
        if user_id is None:
            return {"error": "login_required", "message": "Please log in first so we can save this for you."}
        return {"needs_confirmation": True, "action": {"tool": name, "args": {**args, "confirmed": True}}}

    if services is None or user_id is None:
        return {"error": "login_required", "message": "Please log in to see or create filings."}
    if name == "list_my_filings":
        return {"filings": services.list_filings(user_id)}
    if name == "start_filing":
        return services.start_filing(user_id, args.get("plan", "nil"), args.get("tax_year", "2025-26"), args.get("inputs") or {})
    if name == "request_ca_help":
        return services.request_ca_help(user_id, args.get("topic", "general"), args.get("note", ""))
    return {"error": f"unknown tool {name}"}


ToolRunner = Callable[[str, dict], dict]
