import pytest
from backend.app.models.models import SchemeEligibilityRule
from backend.app.services.scheme_eligibility_service import scheme_eligibility_service

def test_scheme_rule_evaluation_conditions():
    # 1. Less Than Equal (LTE) test
    rule_holding = SchemeEligibilityRule(
        rule_code="TEST_HOLDING",
        field_name="farm_size",
        operator="LTE",
        expected_value="5.0",
        condition_description_en="Small farmer ceiling",
        condition_description_kn="ಸಣ್ಣ ರೈತ ಮಿತಿ"
    )

    st1, exp1 = scheme_eligibility_service._evaluate_rule_condition(rule_holding, {"farm_size": 2.5})
    assert st1 == "SATISFIED"

    st2, exp2 = scheme_eligibility_service._evaluate_rule_condition(rule_holding, {"farm_size": 7.0})
    assert st2 == "NOT_SATISFIED"

    # Missing field test
    st3, exp3 = scheme_eligibility_service._evaluate_rule_condition(rule_holding, {})
    assert st3 == "UNKNOWN"

    # 2. Crop IN List test
    rule_crop = SchemeEligibilityRule(
        rule_code="TEST_MILLETS",
        field_name="current_crops",
        operator="IN",
        expected_value="Ragi,Jowar,Bajra",
        condition_description_en="Millet cultivation",
        condition_description_kn="ಸಿರಿಧಾನ್ಯ ಬೆಳೆ"
    )

    st4, exp4 = scheme_eligibility_service._evaluate_rule_condition(rule_crop, {"current_crops": ["Ragi", "Pulses"]})
    assert st4 == "SATISFIED"

    st5, exp5 = scheme_eligibility_service._evaluate_rule_condition(rule_crop, {"current_crops": ["Sugarcane"]})
    assert st5 == "NOT_SATISFIED"
