"""Decide how much human help a case needs and which plan to offer.

green → preparer files (10% sampled by a CA)      → Nil / Refund return  ₹99
amber → CA review required                        → Expert Review        ₹499
red   → CA-led                                    → Presumptive / Complex ₹999+
"""

PLANS = {
    "nil": {"code": "nil", "name": "Nil / Refund Return", "price_inr": 99,
            "includes": ["Prepared from your AIS + Form 16", "Checked by a tax expert",
                         "E-verify help", "Refund tracking"]},
    "expert": {"code": "expert", "name": "Expert Review (CA sign-off)", "price_inr": 499,
               "includes": ["Everything in Nil", "CA reviews and signs off",
                            "Old vs new regime check", "1 call with a CA"]},
    "presumptive": {"code": "presumptive", "name": "Freelancer / Gig / Small business (ITR-4)", "price_inr": 999,
                    "includes": ["44AD / 44ADA computation", "CA prepared and reviewed", "Notice help for 1 year"]},
    "complex": {"code": "complex", "name": "CA-led filing", "price_inr": 1999,
                "includes": ["Capital gains / foreign assets / notices", "Dedicated CA"]},
}


def triage(inp, itr_form: str, tax: float) -> tuple[str, dict]:
    red = (inp.capital_gains > 0 or getattr(inp, "has_foreign_assets", False) or not inp.resident
           or getattr(inp, "has_notice", False) or itr_form in ("ITR-2", "ITR-3"))
    if red:
        return "red", PLANS["complex"]
    if itr_form == "ITR-4":
        return "red", PLANS["presumptive"]
    amber = (getattr(inp, "multiple_form16", False) or inp.deductions_80c > 0 or inp.deductions_80d > 0
             or getattr(inp, "house_properties", 0) > 0 or tax > 0)
    if amber:
        return "amber", PLANS["expert"]
    return "green", PLANS["nil"]
