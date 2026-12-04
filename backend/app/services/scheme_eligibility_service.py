import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.models import GovernmentScheme, SchemeEligibilityRule, FarmerProfile
from backend.app.schemas.schemas import (
    SchemeAssessmentResponse, SchemeEligibilityResult, ConditionEvaluation
)

logger = logging.getLogger("krishi_mitra.schemes")

class SchemeEligibilityService:
    """
    Deterministic Rule-Based Government Scheme Eligibility Engine.
    Evaluates farmer profiles against central and Karnataka agricultural schemes without LLM hallucination.
    """

    def evaluate_all_schemes(
        self,
        db: Session,
        profile: Optional[FarmerProfile],
        extra_answers: Optional[Dict[str, Any]] = None
    ) -> SchemeAssessmentResponse:
        schemes = db.query(GovernmentScheme).filter(GovernmentScheme.is_active == True).all()
        results: List[SchemeEligibilityResult] = []

        context_data = extra_answers.copy() if extra_answers else {}
        if profile:
            context_data.update({
                "farm_size": profile.farm_size,
                "farm_size_unit": profile.farm_size_unit,
                "state": profile.state,
                "district": profile.district,
                "soil_type": profile.soil_type,
                "irrigation_available": profile.irrigation_available,
                "irrigation_type": profile.irrigation_type,
                "current_crops": profile.current_crops or [],
                "farming_season": profile.farming_season,
            })

        for scheme in schemes:
            evaluated_conditions: List[ConditionEvaluation] = []
            has_unsatisfied = False
            has_unknown = False

            for rule in scheme.rules:
                status, explanation = self._evaluate_rule_condition(rule, context_data)

                if status == "NOT_SATISFIED" and rule.is_mandatory:
                    has_unsatisfied = True
                elif status == "UNKNOWN":
                    has_unknown = True

                evaluated_conditions.append(ConditionEvaluation(
                    rule_code=rule.rule_code,
                    description=rule.condition_description_en,
                    field_name=rule.field_name,
                    status=status,
                    explanation=explanation
                ))

            # Determine overall scheme status deterministically
            if has_unsatisfied:
                overall_status = "POTENTIALLY_INELIGIBLE"
                status_explanation = "One or more mandatory eligibility conditions were not satisfied based on current farm profile data."
            elif has_unknown:
                overall_status = "MORE_INFO_REQUIRED"
                status_explanation = "Some required eligibility fields need verification or additional farmer input."
            else:
                overall_status = "POTENTIALLY_ELIGIBLE"
                status_explanation = "All verified scheme requirements are satisfied based on your farm profile!"

            results.append(SchemeEligibilityResult(
                scheme_id=scheme.id,
                scheme_code=scheme.scheme_code,
                scheme_name=scheme.official_name_en,
                scheme_name_kn=scheme.official_name_kn,
                administering_authority=scheme.administering_authority,
                overall_status=overall_status,
                status_explanation=status_explanation,
                conditions=evaluated_conditions,
                required_documents=scheme.required_documents or [],
                benefits_summary=scheme.benefits_summary,
                application_procedure=scheme.application_procedure,
                official_url=scheme.official_url,
                last_verified_date=scheme.last_verified_date
            ))

        return SchemeAssessmentResponse(
            schemes=results,
            disclaimer=(
                "Eligibility assessments are preliminary rule-based evaluations based on official government guidelines. "
                "Final approval is solely determined by competent agricultural department authorities upon physical document verification."
            )
        )

    def _evaluate_rule_condition(
        self,
        rule: SchemeEligibilityRule,
        data: Dict[str, Any]
    ) -> tuple[str, str]:
        field = rule.field_name
        if field not in data or data[field] is None:
            return "UNKNOWN", f"Farmer information for '{field}' is missing or not yet verified."

        value = data[field]
        expected = rule.expected_value
        op = rule.operator.upper()

        try:
            if op == "LTE":  # Less Than or Equal
                val_float = float(value)
                exp_float = float(expected)
                if val_float <= exp_float:
                    return "SATISFIED", f"Value {val_float} is within the required limit (≤ {exp_float})."
                return "NOT_SATISFIED", f"Value {val_float} exceeds the allowable limit of {exp_float}."

            elif op == "GTE":  # Greater Than or Equal
                val_float = float(value)
                exp_float = float(expected)
                if val_float >= exp_float:
                    return "SATISFIED", f"Value {val_float} meets the minimum requirement (≥ {exp_float})."
                return "NOT_SATISFIED", f"Value {val_float} is below the minimum requirement of {exp_float}."

            elif op == "EQ":  # Equals
                if str(value).strip().lower() == str(expected).strip().lower():
                    return "SATISFIED", f"Condition matched: '{value}'."
                return "NOT_SATISFIED", f"Expected '{expected}', but recorded '{value}'."

            elif op == "IN":  # Member of list
                allowed_items = [i.strip().lower() for i in expected.split(",")]
                if isinstance(value, list):
                    matches = [v for v in value if str(v).strip().lower() in allowed_items]
                    if matches:
                        return "SATISFIED", f"Crops {matches} qualify under this scheme."
                    return "NOT_SATISFIED", f"Recorded crops ({value}) are not among eligible crops: {expected}."
                else:
                    if str(value).strip().lower() in allowed_items:
                        return "SATISFIED", f"'{value}' is an eligible category."
                    return "NOT_SATISFIED", f"'{value}' does not qualify (allowed: {expected})."

            elif op == "CONTAINS":
                if str(expected).strip().lower() in str(value).strip().lower():
                    return "SATISFIED", f"Matched '{expected}' in '{value}'."
                return "NOT_SATISFIED", f"Missing requirement '{expected}'."

            return "UNKNOWN", f"Unrecognized operator: {op}"

        except Exception as e:
            logger.error("Error evaluating rule %s: %s", rule.rule_code, str(e))
            return "UNKNOWN", f"Evaluation error: {str(e)}"

scheme_eligibility_service = SchemeEligibilityService()
