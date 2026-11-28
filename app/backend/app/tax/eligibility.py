"""Nil-return eligibility: must file / should file / optional, plus refund and ITR form."""
from dataclasses import dataclass, asdict, field

from .engine import TaxInput, compute_regime, compare_regimes, gross_total_income
from .rules import get_rules
from .triage import triage


def inr(v: float) -> str:
    """Indian digit grouping: 1234567 -> ₹12,34,567"""
    s = str(int(round(v)))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1])
        s = f"{head},{tail}"
    return f"₹{s}"


@dataclass
class EligibilityInput(TaxInput):
    # Seventh-proviso facts (all optional)
    current_account_deposits: float = 0
    savings_deposits: float = 0
    foreign_travel_spend: float = 0
    electricity_spend: float = 0
    business_turnover: float = 0
    professional_receipts: float = 0
    has_foreign_assets: bool = False
    # Goals
    wants_loss_carry_forward: bool = False
    needs_income_proof: bool = False   # loan / visa / credit card
    # Complexity hints
    multiple_form16: bool = False
    house_properties: int = 0
    is_presumptive_business: bool = False
    has_notice: bool = False


@dataclass
class EligibilityResult:
    verdict: str                 # must_file | should_file | optional
    headline: str
    reasons: list = field(default_factory=list)
    tax_payable: float = 0
    refund_estimate: float = 0
    balance_due: float = 0
    recommended_regime: str = "new"
    regime_comparison: dict = field(default_factory=dict)
    itr_form: str = "ITR-1"
    triage: str = "green"
    plan: dict = field(default_factory=dict)
    flags: list = field(default_factory=list)
    tax_year: str = ""
    assessment_year: str = ""
    rules_verified: bool = True
    disclaimer: str = ("Estimate based on the details you entered. A ZeroFile expert checks "
                       "everything against your AIS / Form 26AS before filing.")


def pick_itr_form(inp: EligibilityInput) -> str:
    rules = get_rules(inp.tax_year)
    total = (inp.salary_income + inp.interest_income + max(inp.house_property_income, 0)
             + inp.business_income + inp.other_income + inp.capital_gains)
    if inp.business_income > 0 and not inp.is_presumptive_business:
        return "ITR-3"
    if not inp.resident or inp.has_foreign_assets or total > rules.itr1_income_limit:
        return "ITR-3" if inp.business_income > 0 else "ITR-2"
    if inp.capital_gains > rules.itr1_ltcg_112a_limit:
        return "ITR-2"
    if inp.is_presumptive_business or inp.business_income > 0:
        return "ITR-4"
    if inp.house_properties > 2 or inp.house_property_income < -2_00_000:
        return "ITR-2"  # >2 houses, or a loss to carry forward
    return "ITR-1"


def check_eligibility(inp: EligibilityInput) -> EligibilityResult:
    rules = get_rules(inp.tax_year)
    m = rules.mandatory_filing
    reasons, flags = [], []

    comparison = compare_regimes(inp)
    best = comparison["recommended"]
    best_result = compute_regime(inp, best, rules)
    tax = best_result.total_tax

    # 1) Income above the basic exemption limit (before rebate and deductions) → must file.
    #    Default regime is NEW, so we test against the new-regime GTI and exemption.
    gti_new = gross_total_income(inp, rules, "new")
    basic_exemption = rules.new.slabs[0][0]
    must = False
    if gti_new > basic_exemption:
        must = True
        reasons.append(f"Your income ({inr(gti_new)} after standard deduction) is above {inr(basic_exemption)}. "
                       "You must file even if your tax is zero. The rebate removes the tax, not the duty to file.")

    # 2) Seventh proviso triggers
    triggers = [
        (inp.current_account_deposits > m["current_account_deposits"], "You deposited more than ₹1 crore in current account(s)."),
        (inp.foreign_travel_spend > m["foreign_travel_spend"], "You spent more than ₹2 lakh on foreign travel."),
        (inp.electricity_spend > m["electricity_spend"], "Your electricity bills were more than ₹1 lakh."),
        (inp.business_turnover > m["business_turnover"], "Your business turnover is more than ₹60 lakh."),
        (inp.professional_receipts > m["professional_receipts"], "Your professional receipts are more than ₹10 lakh."),
        (inp.savings_deposits >= m["savings_deposits"], "You deposited ₹50 lakh or more in savings account(s)."),
        (inp.tds_paid >= (m["tds_tcs_total_senior"] if inp.age >= 60 else m["tds_tcs_total"]),
         f"Your TDS/TCS is {inr(inp.tds_paid)}, which is at or above the mandatory-filing limit."),
        (inp.has_foreign_assets and inp.resident, "You hold foreign assets (must be reported)."),
    ]
    for hit, text in triggers:
        if hit:
            must = True
            reasons.append(text)

    refund = max(0.0, inp.tds_paid - tax)
    balance = max(0.0, tax - inp.tds_paid)

    should = False
    if refund > 0:
        should = True
        reasons.append(f"About {inr(refund)} of the tax already deducted can come back to you as a refund. "
                       "You only get it if you file.")
    if inp.wants_loss_carry_forward:
        should = True
        reasons.append("To carry forward losses you must file before the due date.")
    if inp.needs_income_proof:
        should = True
        reasons.append("An ITR is accepted as income proof for loans, credit cards and visas.")

    if must:
        verdict, headline = "must_file", "You must file your ITR"
    elif should:
        verdict, headline = "should_file", "Filing is optional, but you should file"
    else:
        verdict, headline = "optional", "You don't have to file, but a nil return keeps your record clean"
        reasons.append("Your income is below the limit and no mandatory condition applies.")

    if tax == 0 and verdict != "optional":
        headline += " (your tax is ₹0)"

    if not rules.verified:
        flags.append("Rules for this tax year are provisional until CBDT notifies them.")
    if inp.capital_gains > 0:
        flags.append("Capital gains need a CA review.")
    if not inp.resident:
        flags.append("Non-residents don't get the 87A rebate; a CA will review.")
    if gti_new > 50_00_000:
        flags.append("Income above ₹50 lakh: surcharge and asset disclosure apply; a CA will review.")

    form = pick_itr_form(inp)
    level, plan = triage(inp, form, tax)

    return EligibilityResult(
        verdict=verdict, headline=headline, reasons=reasons, tax_payable=tax,
        refund_estimate=round(refund), balance_due=round(balance), recommended_regime=best,
        regime_comparison=comparison, itr_form=form, triage=level, plan=plan, flags=flags,
        tax_year=rules.tax_year, assessment_year=rules.assessment_year, rules_verified=rules.verified,
    )


def eligibility_dict(inp: EligibilityInput) -> dict:
    return asdict(check_eligibility(inp))
