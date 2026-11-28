"""Tax rules, versioned per tax year.

Each year is plain data. When a Budget changes slabs (or the new Income-tax Act 2025
forms arrive), add a new entry here instead of changing the calculator.

IMPORTANT: rules must be reviewed by the partner CA before each season.
"""
from dataclasses import dataclass, field

INF = float("inf")


@dataclass(frozen=True)
class RegimeRules:
    # list of (upper_limit, rate). The last upper limit is INF.
    slabs: tuple
    standard_deduction_salary: int
    rebate_income_limit: int        # 87A: rebate allowed if taxable income <= this
    rebate_max: int                 # 87A: maximum rebate amount
    marginal_relief_on_rebate: bool  # new regime: relief just above the rebate limit
    allows_deductions: bool          # old regime allows 80C/80D/80TTA etc.


@dataclass(frozen=True)
class YearRules:
    tax_year: str                    # e.g. "FY 2025-26"
    assessment_year: str             # e.g. "AY 2026-27"
    act: str
    new: RegimeRules
    old: RegimeRules
    old_senior_slabs: tuple          # 60-79 years
    old_super_senior_slabs: tuple    # 80+ years
    cess_rate: float = 0.04
    # Seventh proviso to s.139(1) + Rule 12AB thresholds
    mandatory_filing: dict = field(default_factory=dict)
    itr1_income_limit: int = 50_00_000
    itr1_ltcg_112a_limit: int = 1_25_000
    deduction_caps: dict = field(default_factory=dict)
    due_dates: dict = field(default_factory=dict)
    verified: bool = True            # False = provisional, show a warning in the UI


_NEW_FY2526 = RegimeRules(
    slabs=((4_00_000, 0.0), (8_00_000, 0.05), (12_00_000, 0.10), (16_00_000, 0.15),
           (20_00_000, 0.20), (24_00_000, 0.25), (INF, 0.30)),
    standard_deduction_salary=75_000,
    rebate_income_limit=12_00_000,
    rebate_max=60_000,
    marginal_relief_on_rebate=True,
    allows_deductions=False,
)

_OLD_FY2526 = RegimeRules(
    slabs=((2_50_000, 0.0), (5_00_000, 0.05), (10_00_000, 0.20), (INF, 0.30)),
    standard_deduction_salary=50_000,
    rebate_income_limit=5_00_000,
    rebate_max=12_500,
    marginal_relief_on_rebate=False,
    allows_deductions=True,
)

_MANDATORY = {
    "current_account_deposits": 1_00_00_000,
    "foreign_travel_spend": 2_00_000,
    "electricity_spend": 1_00_000,
    "business_turnover": 60_00_000,
    "professional_receipts": 10_00_000,
    "tds_tcs_total": 25_000,
    "tds_tcs_total_senior": 50_000,
    "savings_deposits": 50_00_000,
}

_CAPS = {"80C": 1_50_000, "80D": 25_000, "80D_senior": 50_000, "80TTA": 10_000, "80TTB": 50_000}

RULES: dict[str, YearRules] = {
    "2025-26": YearRules(
        tax_year="FY 2025-26",
        assessment_year="AY 2026-27",
        act="Income-tax Act, 1961",
        new=_NEW_FY2526,
        old=_OLD_FY2526,
        old_senior_slabs=((3_00_000, 0.0), (5_00_000, 0.05), (10_00_000, 0.20), (INF, 0.30)),
        old_super_senior_slabs=((5_00_000, 0.0), (10_00_000, 0.20), (INF, 0.30)),
        mandatory_filing=_MANDATORY,
        deduction_caps=_CAPS,
        due_dates={"original_itr1_itr2": "2026-07-31", "original_itr3_itr4": "2026-08-31",
                   "belated": "2026-12-31", "revised": "2027-03-31"},
        verified=True,
    ),
    # Tax Year 2026-27 under the Income-tax Act, 2025 (filed in 2027).
    # PROVISIONAL: same rates assumed until CBDT notifies the new forms and rules.
    "2026-27": YearRules(
        tax_year="Tax Year 2026-27",
        assessment_year="(filed in 2027)",
        act="Income-tax Act, 2025",
        new=_NEW_FY2526,
        old=_OLD_FY2526,
        old_senior_slabs=((3_00_000, 0.0), (5_00_000, 0.05), (10_00_000, 0.20), (INF, 0.30)),
        old_super_senior_slabs=((5_00_000, 0.0), (10_00_000, 0.20), (INF, 0.30)),
        mandatory_filing=_MANDATORY,
        deduction_caps=_CAPS,
        due_dates={"original_itr1_itr2": "2027-07-31 (to be confirmed)",
                   "original_itr3_itr4": "2027-08-31 (to be confirmed)"},
        verified=False,
    ),
}

DEFAULT_YEAR = "2025-26"


def get_rules(year: str | None = None) -> YearRules:
    key = year or DEFAULT_YEAR
    if key not in RULES:
        raise ValueError(f"Unknown tax year '{key}'. Available: {', '.join(RULES)}")
    return RULES[key]
