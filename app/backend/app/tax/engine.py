"""Income-tax calculator for individuals (new and old regime).

Pure Python, no database and no AI, so every result is repeatable and testable.
Scope (on purpose): resident individuals with salary / pension, interest and other
income, simple house property and presumptive business income. Capital gains,
surcharge (>50 lakh) and special-rate income are flagged for CA review.
"""
from dataclasses import dataclass, asdict, field

from .rules import YearRules, get_rules


@dataclass
class TaxInput:
    tax_year: str = "2025-26"
    age: int = 30
    resident: bool = True
    salary_income: float = 0          # gross salary or pension
    interest_income: float = 0        # savings + FD interest
    savings_interest: float = 0       # part of interest_income from savings accounts
    house_property_income: float = 0  # net, can be negative (loss), simple cases only
    business_income: float = 0        # presumptive (44AD / 44ADA) profit
    other_income: float = 0
    capital_gains: float = 0          # any amount → CA review
    deductions_80c: float = 0
    deductions_80d: float = 0
    tds_paid: float = 0               # TDS + TCS + advance tax already paid


@dataclass
class RegimeResult:
    regime: str
    gross_total_income: float
    deductions: float
    taxable_income: float
    tax_on_income: float
    rebate_87a: float
    marginal_relief: float
    cess: float
    total_tax: float
    slab_breakup: list = field(default_factory=list)


def _slab_tax(income: float, slabs: tuple) -> tuple[float, list]:
    tax, lower, breakup = 0.0, 0.0, []
    for upper, rate in slabs:
        if income <= lower:
            break
        portion = min(income, upper) - lower
        part_tax = portion * rate
        if portion > 0:
            breakup.append({"from": lower, "to": None if upper == float("inf") else upper,
                            "rate": rate, "amount": round(portion), "tax": round(part_tax)})
        tax += part_tax
        lower = upper
    return tax, breakup


def _round10(x: float) -> float:
    """Section 288B: tax is rounded to the nearest multiple of ₹10."""
    return float(int((x + 5) // 10 * 10)) if x > 0 else 0.0


def gross_total_income(inp: TaxInput, rules: YearRules, regime: str) -> float:
    r = rules.new if regime == "new" else rules.old
    salary = max(0.0, inp.salary_income - (r.standard_deduction_salary if inp.salary_income > 0 else 0))
    salary = min(salary, inp.salary_income)
    hp = inp.house_property_income
    if regime == "new":
        hp = max(hp, 0.0)  # new regime: house-property loss can't be set off against other income
    else:
        hp = max(hp, -2_00_000)
    total = salary + inp.interest_income + hp + inp.business_income + inp.other_income + inp.capital_gains
    return max(0.0, total)


def compute_regime(inp: TaxInput, regime: str = "new", rules: YearRules | None = None) -> RegimeResult:
    rules = rules or get_rules(inp.tax_year)
    r = rules.new if regime == "new" else rules.old
    gti = gross_total_income(inp, rules, regime)

    deductions = 0.0
    if r.allows_deductions:
        caps = rules.deduction_caps
        senior = inp.age >= 60
        deductions += min(inp.deductions_80c, caps["80C"])
        deductions += min(inp.deductions_80d, caps["80D_senior"] if senior else caps["80D"])
        if senior:
            deductions += min(inp.interest_income, caps["80TTB"])
        else:
            deductions += min(inp.savings_interest, caps["80TTA"])
    deductions = min(deductions, gti)
    taxable = max(0.0, gti - deductions)

    if regime == "old" and inp.age >= 80:
        slabs = rules.old_super_senior_slabs
    elif regime == "old" and inp.age >= 60:
        slabs = rules.old_senior_slabs
    else:
        slabs = r.slabs
    tax, breakup = _slab_tax(taxable, slabs)

    rebate = 0.0
    relief = 0.0
    if inp.resident:
        if taxable <= r.rebate_income_limit:
            rebate = min(tax, r.rebate_max)
        elif r.marginal_relief_on_rebate:
            excess = taxable - r.rebate_income_limit
            if tax > excess:
                relief = tax - excess
    after_rebate = max(0.0, tax - rebate - relief)
    cess = after_rebate * rules.cess_rate
    total = _round10(after_rebate + cess)

    return RegimeResult(
        regime=regime, gross_total_income=round(gti), deductions=round(deductions),
        taxable_income=round(taxable), tax_on_income=round(tax), rebate_87a=round(rebate),
        marginal_relief=round(relief), cess=round(cess), total_tax=total, slab_breakup=breakup,
    )


def compare_regimes(inp: TaxInput) -> dict:
    rules = get_rules(inp.tax_year)
    new = compute_regime(inp, "new", rules)
    old = compute_regime(inp, "old", rules)
    better = "new" if new.total_tax <= old.total_tax else "old"
    return {
        "tax_year": rules.tax_year,
        "new": asdict(new),
        "old": asdict(old),
        "recommended": better,
        "saving": abs(new.total_tax - old.total_tax),
        "rules_verified": rules.verified,
    }
