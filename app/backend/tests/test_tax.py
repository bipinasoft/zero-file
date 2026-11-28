"""Tax engine tests. Run: cd backend && pytest -q"""
from app.tax import TaxInput, compute_regime, compare_regimes, EligibilityInput, check_eligibility


def test_new_regime_zero_tax_up_to_12_75_lakh_salary():
    r = compute_regime(TaxInput(salary_income=12_75_000), "new")
    assert r.taxable_income == 12_00_000
    assert r.total_tax == 0


def test_new_regime_marginal_relief_just_above_12_lakh():
    # taxable 12,10,000 → slab tax 61,500, but relief limits tax to the excess (10,000)
    r = compute_regime(TaxInput(other_income=12_10_000), "new")
    assert r.tax_on_income == 61_500
    assert r.marginal_relief == 51_500
    assert r.total_tax == 10_400  # 10,000 + 4% cess


def test_new_regime_tax_at_16_lakh():
    # slabs: 4-8L 20k, 8-12L 40k, 12-16L 60k = 1,20,000 + 4% cess = 1,24,800
    r = compute_regime(TaxInput(other_income=16_00_000), "new")
    assert r.total_tax == 1_24_800


def test_old_regime_with_deductions():
    inp = TaxInput(salary_income=8_00_000, deductions_80c=1_50_000, deductions_80d=25_000)
    r = compute_regime(inp, "old")
    assert r.taxable_income == 5_75_000
    # 2.5-5L 12,500 + 75,000*20% 15,000 = 27,500 + cess 1,100 = 28,600
    assert r.total_tax == 28_600


def test_old_regime_rebate_under_5_lakh():
    r = compute_regime(TaxInput(salary_income=5_50_000), "old")
    assert r.taxable_income == 5_00_000
    assert r.total_tax == 0


def test_compare_recommends_new_for_simple_salary():
    c = compare_regimes(TaxInput(salary_income=10_00_000))
    assert c["recommended"] == "new"
    assert c["new"]["total_tax"] == 0


def test_low_income_with_tds_is_should_file_with_refund():
    res = check_eligibility(EligibilityInput(salary_income=3_50_000, tds_paid=12_000))
    assert res.verdict == "should_file"
    assert res.refund_estimate == 12_000
    assert res.itr_form == "ITR-1"
    assert res.triage == "green"
    assert res.plan["price_inr"] == 99


def test_ten_lakh_salary_must_file_but_zero_tax():
    res = check_eligibility(EligibilityInput(salary_income=10_00_000))
    assert res.verdict == "must_file"
    assert res.tax_payable == 0
    assert "tax is ₹0" in res.headline


def test_tiny_income_is_optional():
    res = check_eligibility(EligibilityInput(interest_income=40_000, savings_interest=10_000))
    assert res.verdict == "optional"


def test_seventh_proviso_foreign_travel_forces_filing():
    res = check_eligibility(EligibilityInput(salary_income=2_00_000, foreign_travel_spend=2_50_000))
    assert res.verdict == "must_file"
    assert any("foreign travel" in r for r in res.reasons)


def test_senior_tds_threshold_is_50k():
    res = check_eligibility(EligibilityInput(age=65, interest_income=3_00_000, tds_paid=30_000))
    assert not any("mandatory-filing limit" in r for r in res.reasons)


def test_capital_gains_routes_to_ca():
    res = check_eligibility(EligibilityInput(salary_income=6_00_000, capital_gains=2_00_000))
    assert res.itr_form == "ITR-2"
    assert res.triage == "red"


def test_presumptive_business_gets_itr4():
    res = check_eligibility(EligibilityInput(business_income=5_00_000, is_presumptive_business=True))
    assert res.itr_form == "ITR-4"
    assert res.plan["code"] == "presumptive"


def test_provisional_year_is_flagged():
    res = check_eligibility(EligibilityInput(tax_year="2026-27", salary_income=5_00_000))
    assert res.rules_verified is False
    assert any("provisional" in f for f in res.flags)
