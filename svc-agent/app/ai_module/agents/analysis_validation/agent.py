import json

from typing import Any
from copy import deepcopy
from math import isclose, isfinite
from pydantic import ValidationError

from app.ai_module.agents.analysis_validation.models import (
    AnalysisValidationRequest,
    AnalysisValidationResult,
    FindingSeverity,
    MissingInformation,
    ReceivedAgentResult,
    ValidatedAgentResult,
    ValidationCriterion,
    ValidationFinding,
    ValidationObservation,
    ValidationRestriction,
    ValidationStatus,
    derive_overall_status
)

from app.inference_module.evaluators.rule_evaluator import RuleEngine
from app.toolbox_module.bayes_tools.tool_functions_bayes import BayesTool
from app.context_module.nutritional_profile.models import (
    NutritionalContext,
)
from app.context_module.food_profile.models import (
    FoodContext
)
from app.toolbox_module.general_tools.models.input_models_general import (
    Rule,
    EvaluationResult,
    TruthValue,
    BayesEvidenceSignals,
    BayesReasoningRequirements,
)
from app.toolbox_module.general_tools.models.output_models_general import (
    VisionToolResult,
)
from app.probabilistic_module.evidence import EvidenceProcessor
from app.ai_module.agents.analysis_validation.handling_models import (
    ResultHandlingRequest,
    ResultHandlingReport,
)
from app.ai_module.agents.analysis_validation.result_handler import (
    ResultHandler,
)


class AnalysisValidationAgent:
    """Analyze and validate results received from specialized agents."""

    RULE_CRITERIA: dict[str, ValidationCriterion] = {
        "SAFE_001": "CV02",
        "SAFE_002": "CV02",
        "FOOD_001": "CV02",
        "FOOD_002": "CV02",
        "FOOD_003": "CV04",
        "GOAL_001": "CV03",
        "GOAL_002": "CV03",
        "DATA_001": "CV03",
        "DATA_002": "CV03",
        "DATA_003": "CV03",
        "DATA_004": "CV02",
        "DATA_005": "CV02",
    }

    RULE_CONCLUSION_SEVERITIES: dict[str, FindingSeverity] = {
        "POSSIBLE_ALLERGEN_CONFLICT": "critical",
        "INGREDIENTS_UNVERIFIED": "missing_information",
        "USER_AVOIDED_FOOD": "constraint",
        "FOOD_UNAVAILABLE": "constraint",
        "PREFERRED_FOOD_MATCH": "informational",
        "CALORIE_TARGET_REACHED": "informational",
        "PROTEIN_TARGET_REACHED": "informational",
        "CALORIE_TARGET_MISSING": "missing_information",
        "CALORIE_INTAKE_MISSING": "missing_information",
        "REMAINING_CALORIES_UNKNOWN": "missing_information",
        "FOOD_NUTRITION_UNKNOWN": "missing_information",
        "NUTRITION_DATA_UNVERIFIED": "warning",
    }

    RULE_MISSING_FACTS: dict[str, str] = {
        "INGREDIENTS_UNVERIFIED": "food.ingredients",
        "CALORIE_TARGET_MISSING": "goals.calorie_target_kcal",
        "CALORIE_INTAKE_MISSING": "current_consumption.calories_kcal",
        "REMAINING_CALORIES_UNKNOWN": "remaining_nutrients.calories_kcal",
        "FOOD_NUTRITION_UNKNOWN": "food.calories_kcal",
    }

    BLOCKING_RULE_CONCLUSIONS: set[str] = {
        "POSSIBLE_ALLERGEN_CONFLICT",
        "USER_AVOIDED_FOOD",
        "FOOD_UNAVAILABLE",
    }

    SAFETY_RULE_IDS: set[str] = {
        "SAFE_001",
        "SAFE_002",
        "FOOD_001",
        "FOOD_002",
    }

    BAYES_SCENARIO_EVIDENCE: dict[str, set[str]] = {
        "meal_suitability": {
            "macros_ok",
            "restrictions_ok",
            "preferred_food",
        },
        "nutritional_priority": {
            "protein_below_target",
            "calories_below_target",
            "balanced_goal",
        },
        "recommendation_confidence": {
            "high_vision_confidence",
            "nutrition_data_available",
            "context_complete",
            "evidence_consistent",
        },
    }

    BAYES_SCENARIO_DECISIONS: dict[str, set[str]] = {
        "meal_suitability": {
            "recommend",
            "recommend_with_caution",
            "do_not_recommend",
        },
        "nutritional_priority": {
            "prioritize_protein",
            "prioritize_calories",
            "maintain_balance",
            "request_more_context",
        },
        "recommendation_confidence": {
            "accept_recommendation",
            "accept_with_review",
            "request_more_context",
        },
    }

    NUTRIENT_CONTEXT_FIELDS: dict[str, tuple[str, str, float]] = {
        "calories": (
            "calorie_target_kcal",
            "calories_kcal",
            1.0,
        ),
        "protein": (
            "protein_target_g",
            "protein_g",
            0.1,
        ),
        "fats": (
            "fats_target_g",
            "fats_g",
            0.1,
        ),
        "carbohydrates": (
            "carbohydrates_target_g",
            "carbohydrates_g",
            0.1,
        ),
    }

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.bayes_tool = BayesTool()
        self.result_handler = ResultHandler()

    def run(self, request: AnalysisValidationRequest) -> AnalysisValidationResult:
        """Execute the complete analysis and validation workflow."""

        validated_results: list[ValidatedAgentResult] = []

        # 1. Validate each received result independently.

        for received_result in request.results:

            try:
                validated_result = self._validate_result(
                    received_result,
                    request,
                )

            except Exception as error:
                validated_result = ValidatedAgentResult(
                    result_id=received_result.result_id,
                    source_agent=received_result.source_agent,
                    status="error",
                    summary=(
                        "The individual validation workflow "
                        "could not be completed."
                    ),
                    evaluated_criteria=[],
                    findings=[
                        ValidationFinding(
                            criterion="CV01",
                            severity="warning",
                            code="INDIVIDUAL_VALIDATION_ERROR",
                            message=(
                                "An unexpected error occurred "
                                "during individual validation."
                            ),
                            source="direct_validation",
                            affected_result_id=(
                                received_result.result_id
                            ),
                            metadata={
                                "error_type": type(error).__name__,
                            },
                        ),
                    ],
                )

            validated_results.append(validated_result)

        # 2. Determine the overall validation status.

        overall_status = derive_overall_status(
            validated_results,
        )

        # 3. Calculate the individual status distribution.

        status_counts: dict[ValidationStatus, int] = {
            "approved": 0,
            "approved_with_warnings": 0,
            "insufficient_information": 0,
            "blocked": 0,
            "error": 0,
        }

        for validated_result in validated_results:
            status_counts[validated_result.status] += 1

        # 4. Generate the overall validation summary.

        summary = (
            f"Validation completed for "
            f"{len(validated_results)} result(s). "
            f"Approved: {status_counts['approved']}; "
            f"approved with warnings: "
            f"{status_counts['approved_with_warnings']}; "
            f"insufficient information: "
            f"{status_counts['insufficient_information']}; "
            f"blocked: {status_counts['blocked']}; "
            f"errors: {status_counts['error']}."
        )

        # 5. Build the final structured response.

        return AnalysisValidationResult(
            status=overall_status,
            query=request.query,
            summary=summary,
            results=validated_results,
        )

    def run_with_report(self, request: ResultHandlingRequest) -> ResultHandlingReport:
        """Validate agent results and generate a structured handling report."""

        validation_result = self.run(
            request.validation_request,
        )

        return self.result_handler.handle(
            request,
            validation_result,
        )

    def _validate_result(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest) -> ValidatedAgentResult:
        """Execute the indvidual analysis and validation workflow."""

        findings: list[ValidationFinding] = []
        restrictions: list[ValidationRestriction] = []
        observations: list[ValidationObservation] = []
        missing_information: list[MissingInformation] = []

        rules_result: EvaluationResult | None = None
        bayes_results: list[dict[str, Any]] = []

        evaluated_criteria: set[ValidationCriterion] = set()

        required_evaluation_failed = False

        # 1. Validate result integrity.

        integrity_status, integrity_findings = (
            self._validate_integrity(received_result)
        )

        findings.extend(integrity_findings)
        evaluated_criteria.add("CV01")

        # 2. Select applicable validation criteria.

        criteria = self._select_applicable_criteria(
            received_result,
        )

        # 3. Validate received content.

        if integrity_status is None:
            content_findings, content_missing = (
                self._validate_received_content(
                    received_result,
                )
            )

            findings.extend(content_findings)
            missing_information.extend(content_missing)

            evaluated_criteria.update({"CV05", "CV06"})

        # 4. Validate nutritional context consistency.

        context_findings, context_missing = (
            self._validate_context_consistency(
                received_result,
                request,
                criteria,
            )
        )

        findings.extend(context_findings)
        missing_information.extend(context_missing)

        if (
            "CV03" in criteria
            and request.nutritional_context is not None
        ):
            evaluated_criteria.add("CV06")

        # 5. Perform direct safety validation.

        safety_findings, safety_restrictions, safety_missing = (
            self._validate_safety_information(
                received_result,
                request,
                criteria,
            )
        )

        findings.extend(safety_findings)
        restrictions.extend(safety_restrictions)
        missing_information.extend(safety_missing)

        (
            normalized_findings,
            normalized_restrictions,
        ) = self._validate_normalized_food_restrictions(
            received_result,
            request,
            criteria,
        )

        findings.extend(normalized_findings)
        restrictions.extend(normalized_restrictions)

        if "CV02" in criteria:
            evaluated_criteria.add("CV02")

        # 6. Execute applicable deterministic rules.

        rule_criteria = list(criteria)

        if context_missing:
            rule_criteria = [
                criterion
                for criterion in rule_criteria
                if criterion != "CV03"
            ]

        if self._requires_rules(rule_criteria):

            try:
                rules_result = self._evaluate_rules(
                    received_result,
                    request,
                    rule_criteria,
                )

                if rules_result is None:
                    raise RuntimeError(
                        "Required rule evaluation is unavailable."
                    )

                (
                    rule_findings,
                    rule_restrictions,
                    rule_observations,
                    rule_missing,
                ) = self._process_rule_conclusions(
                    received_result,
                    request,
                    rules_result,
                )

                findings.extend(rule_findings)
                restrictions.extend(rule_restrictions)
                observations.extend(rule_observations)
                missing_information.extend(rule_missing)

                unknown_findings, unknown_missing = (
                    self._process_unknown_rules(
                        received_result,
                        rules_result,
                    )
                )

                findings.extend(unknown_findings)
                missing_information.extend(unknown_missing)

                evaluated_criteria.update(
                    criterion
                    for criterion in rule_criteria
                    if criterion in {"CV02", "CV03", "CV04"}
                )

            except Exception as error:
                required_evaluation_failed = True

                findings.append(
                    ValidationFinding(
                        criterion="CV01",
                        severity="warning",
                        code="RULES_EVALUATION_ERROR",
                        message=(
                            "The required deterministic "
                            "evaluation could not be completed."
                        ),
                        source="rules",
                        affected_result_id=(
                            received_result.result_id
                        ),
                        metadata={
                            "error_type": type(error).__name__,
                        },
                    )
                )

        # 7. Consolidate preliminary validation records.

        (
            findings,
            restrictions,
            observations,
            missing_information,
        ) = self._consolidate_validation_records(
            findings,
            restrictions,
            observations,
            missing_information,
        )

        # 8. Determine whether Bayesian evaluation is allowed.

        bayes_integrity_status = integrity_status

        if (
            bayes_integrity_status is None
            and any(
                finding.code == "UNRECOGNIZED_AGENT_STATUS"
                for finding in findings
            )
        ):
            bayes_integrity_status = "insufficient_information"

        can_execute_bayes = (
            not required_evaluation_failed
            and bool(received_result.bayes_requests)
            and self._can_execute_bayes(
                bayes_integrity_status,
                findings,
                restrictions,
                missing_information,
            )
        )

        # 9. Execute and interpret Bayesian scenarios.

        if can_execute_bayes:
            evaluated_criteria.add("CV07")

            bayes_results, bayes_execution_findings = (
                self._evaluate_bayes(
                    received_result,
                    request,
                    bayes_integrity_status,
                    rules_result,
                    findings,
                    restrictions,
                    missing_information,
                )
            )

            findings.extend(bayes_execution_findings)

            (
                bayes_findings,
                bayes_restrictions,
                bayes_observations,
            ) = self._process_bayes_results(
                received_result,
                bayes_results,
                bayes_execution_findings,
            )

            findings.extend(bayes_findings)
            restrictions.extend(bayes_restrictions)
            observations.extend(bayes_observations)

        # 10. Consolidate final validation records.

        (
            findings,
            restrictions,
            observations,
            missing_information,
        ) = self._consolidate_validation_records(
            findings,
            restrictions,
            observations,
            missing_information,
        )

        evaluated_criteria.update(
            finding.criterion
            for finding in findings
        )

        # 11. Determine individual validation status.

        status = self._determine_validation_status(
            integrity_status,
            findings,
            restrictions,
            missing_information,
            bayes_results,
            required_evaluation_failed=(
                required_evaluation_failed
            ),
        )

        # 12. Generate the individual validation summary.

        summaries: dict[ValidationStatus, str] = {
            "approved": (
                "The received result passed the applied "
                "validation checks."
            ),
            "approved_with_warnings": (
                "The received result may be used subject "
                "to the recorded warnings and restrictions."
            ),
            "insufficient_information": (
                "Additional or corrected information is "
                "required before approving the result."
            ),
            "blocked": (
                "The received result must not be used "
                "as an approved recommendation due to "
                "blocking validation conditions."
            ),
            "error": (
                "The received result could not be validated "
                "due to an execution or integrity error."
            ),
        }

        # 13. Build the structured individual result.

        return ValidatedAgentResult(
            result_id=received_result.result_id,
            source_agent=received_result.source_agent,
            status=status,
            summary=summaries[status],
            evaluated_criteria=sorted(evaluated_criteria),
            findings=findings,
            restrictions=restrictions,
            observations=observations,
            missing_information=missing_information,
            rules_result=rules_result,
            bayes_results=bayes_results,
        )

    def _validate_integrity(self, received_result: ReceivedAgentResult) -> tuple[ValidationStatus | None, list[ValidationFinding]]:
        """Validate the structural integrity of a received result."""

        payload = received_result.payload

        status = payload.get("status")
        success = payload.get("success")

        validation_status: ValidationStatus | None = None
        findings: list[ValidationFinding] = []

        if not payload:
            validation_status = "error"
            code = "EMPTY_AGENT_RESULT"
            message = "The received agent result is empty."
            severity = "warning"

        elif "success" in payload and not isinstance(success, bool):
            validation_status = "error"
            code = "INVALID_SUCCESS_INDICATOR"
            message = "The result success indicator is invalid."
            severity = "warning"

        elif "status" in payload and (
            not isinstance(status, str) or not status.strip()
        ):
            validation_status = "error"
            code = "INVALID_RESULT_STATUS"
            message = "The received result status is invalid."
            severity = "warning"

        elif status == "error":
            validation_status = "error"
            code = "AGENT_EXECUTION_ERROR"
            message = "The source agent reported an execution error."
            severity = "warning"

        elif status == "no_information":
            validation_status = "insufficient_information"
            code = "AGENT_INFORMATION_UNAVAILABLE"
            message = "The source agent did not obtain sufficient information."
            severity = "missing_information"

        elif status == "uncertain":
            validation_status = "insufficient_information"
            code = "UNCERTAIN_AGENT_RESULT"
            message = "The source agent reported an uncertain result."
            severity = "missing_information"

        elif success is False:
            validation_status = "error"
            code = "UNSUCCESSFUL_AGENT_RESULT"
            message = "The source agent reported an unsuccessful execution."
            severity = "warning"

        elif status is not None and status not in {
            "success",
            "identified",
        }:
            code = "UNRECOGNIZED_AGENT_STATUS"
            message = "The received result contains an unrecognized status."
            severity = "warning"

        else:
            return None, findings

        findings.append(
            ValidationFinding(
                criterion="CV01",
                severity=severity,
                code=code,
                message=message,
                source="direct_validation",
                affected_result_id=received_result.result_id,
            )
        )

        return validation_status, findings

    def _select_applicable_criteria(self, received_result: ReceivedAgentResult) -> list[ValidationCriterion]:
        """Determine the applicable validation criteria."""

        criteria: set[ValidationCriterion] = {
            "CV01",
            "CV05",
            "CV06",
        }

        if (
            received_result.food_facts is not None
            or "candidate_food" in received_result.payload
        ):
            criteria.update({
                "CV02",
                "CV03",
                "CV04",
            })

        for bayes_request in received_result.bayes_requests:
            criteria.add("CV07")

            if bayes_request.scenario_id == "meal_suitability":
                criteria.update({
                    "CV02",
                    "CV03",
                    "CV04",
                })

            elif bayes_request.scenario_id == "nutritional_priority":
                criteria.add("CV03")

        return sorted(criteria)

    def _requires_rules(self, criteria: list[ValidationCriterion]) -> bool:
        """Determine whether deterministic evaluation is required."""

        rules_criteria = {
            "CV02",
            "CV03",
            "CV04",
        }

        return any(
            criterion in rules_criteria
            for criterion in criteria
        )

    def _prepare_rule_facts(self, received_result: ReceivedAgentResult, context_facts: dict[str, Any]) -> dict[str, Any]:
        """Prepare nutritional and candidate food facts for Rules."""

        facts = deepcopy(context_facts)

        if received_result.food_facts is None:
            return facts

        food_data = received_result.food_facts.model_dump(
            exclude_none=True,
        )

        for field_name, value in food_data.items():
            facts[f"food.{field_name}"] = value

        return facts

    def _select_applicable_rules(self, rules: list[Rule], criteria: list[ValidationCriterion]) -> list[Rule]:
        """Select enabled rules associated with applicable criteria."""

        unmapped_rules = [
            rule.id
            for rule in rules
            if rule.enabled
            and rule.id not in self.RULE_CRITERIA
        ]

        if unmapped_rules:
            raise ValueError(
                "Unmapped rules found: "
                + ", ".join(sorted(unmapped_rules))
            )

        return [
            rule
            for rule in rules
            if rule.enabled
            and self.RULE_CRITERIA.get(rule.id) in criteria
        ]

    def _evaluate_rules(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest, criteria: list[ValidationCriterion]) -> EvaluationResult | None:
        """Execute deterministic evaluation when applicable."""

        if not self._requires_rules(criteria):
            return None

        nutritional_context = (
            request.nutritional_context
            if request.nutritional_context is not None
            else NutritionalContext()
        )

        engine = RuleEngine(
            session_id=self.session_id,
            nutritional_context=nutritional_context,
            food_context=FoodContext(),
        )

        with open(
            engine.rules_path,
            "r",
            encoding="utf-8",
        ) as file:
            rules_data = json.load(file)

        rules = [
            Rule.model_validate(rule_data)
            for rule_data in rules_data["rules"]
        ]

        applicable_rules = self._select_applicable_rules(
            rules,
            criteria,
        )

        facts = self._prepare_rule_facts(
            received_result,
            engine.facts,
        )

        return engine.evaluate(
            facts,
            applicable_rules,
        )

    def _process_rule_conclusions(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest, evaluation: EvaluationResult) -> tuple[
        list[ValidationFinding],
        list[ValidationRestriction],
        list[ValidationObservation],
        list[MissingInformation],
    ]:
        """Transform activated rule conclusions into validation records."""

        findings: list[ValidationFinding] = []
        restrictions: list[ValidationRestriction] = []
        observations: list[ValidationObservation] = []
        missing_information: list[MissingInformation] = []

        result_id = received_result.result_id

        context = request.nutritional_context

        registered_allergies = (
            context.food_restrictions.allergies
            if context is not None
            and context.food_restrictions is not None
            else []
        )

        for rule_result in evaluation.rule_results:
            if rule_result.status != TruthValue.TRUE:
                continue

            conclusion = rule_result.conclusion

            if conclusion is None:
                raise ValueError(
                    f"Activated rule '{rule_result.rule_id}' "
                    "does not contain a conclusion."
                )

            code = conclusion.code
            message = conclusion.message

            if code not in self.RULE_CONCLUSION_SEVERITIES:
                raise ValueError(
                    f"Unmapped rule conclusion: {code}"
                )

            if (
                code == "INGREDIENTS_UNVERIFIED"
                and not registered_allergies
            ):
                continue

            severity = self.RULE_CONCLUSION_SEVERITIES[code]

            criterion = self.RULE_CRITERIA[
                rule_result.rule_id
            ]

            if code.startswith("CALORIE_") and severity == "missing_information":
                criterion = "CV05"

            elif code in {
                "REMAINING_CALORIES_UNKNOWN",
                "FOOD_NUTRITION_UNKNOWN",
                "NUTRITION_DATA_UNVERIFIED",
            }:
                criterion = "CV05"

            findings.append(
                ValidationFinding(
                    criterion=criterion,
                    severity=severity,
                    code=code,
                    message=message,
                    source="rules",
                    affected_result_id=result_id,
                    metadata={
                        "rule_id": rule_result.rule_id,
                        "rule_name": rule_result.rule_name,
                        "conclusion_type": conclusion.type,
                    },
                )
            )

            if code in self.BLOCKING_RULE_CONCLUSIONS:
                restrictions.append(
                    ValidationRestriction(
                        code=code,
                        message=(
                            "Do not recommend the affected "
                            "candidate food as provided."
                        ),
                        source="rules",
                        affected_result_id=result_id,
                        blocking=True,
                    )
                )

            elif severity == "missing_information":
                missing_information.append(
                    MissingInformation(
                        fact=self.RULE_MISSING_FACTS[code],
                        reason=message,
                        affected_result_id=result_id,
                        required=(
                            code == "INGREDIENTS_UNVERIFIED"
                        ),
                    )
                )

            elif severity in {"warning", "informational"}:
                observations.append(
                    ValidationObservation(
                        code=code,
                        message=message,
                        source="rules",
                        affected_result_id=result_id,
                    )
                )

        return (
            findings,
            restrictions,
            observations,
            missing_information,
        )

    def _process_unknown_rules(self, received_result: ReceivedAgentResult, evaluation: EvaluationResult) -> tuple[
        list[ValidationFinding],
        list[MissingInformation],
    ]:
        """Process rules that could not be conclusively evaluated."""

        findings: list[ValidationFinding] = []
        missing_information: list[MissingInformation] = []

        result_id = received_result.result_id

        for rule_result in evaluation.rule_results:
            if rule_result.status != TruthValue.UNKNOWN:
                continue

            if rule_result.rule_id in self.SAFETY_RULE_IDS:
                continue

            findings.append(
                ValidationFinding(
                    criterion=self.RULE_CRITERIA[
                        rule_result.rule_id
                    ],
                    severity="missing_information",
                    code="RULE_EVALUATION_INDETERMINATE",
                    message=(
                        f"Rule '{rule_result.rule_id}' "
                        "could not be conclusively evaluated."
                    ),
                    source="rules",
                    affected_result_id=result_id,
                    metadata={
                        "rule_id": rule_result.rule_id,
                        "rule_name": rule_result.rule_name,
                        "missing_facts": rule_result.missing_facts,
                    },
                )
            )

            for fact in rule_result.missing_facts:
                missing_information.append(
                    MissingInformation(
                        fact=fact,
                        reason=(
                            f"Fact required to evaluate "
                            f"rule '{rule_result.rule_id}'."
                        ),
                        affected_result_id=result_id,
                        required=False,
                    )
                )

        return findings, missing_information

    def _validate_safety_information(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest, criteria: list[ValidationCriterion]) -> tuple[
        list[ValidationFinding],
        list[ValidationRestriction],
        list[MissingInformation],
    ]:
        """Validate the availability and consistency of safety facts."""

        findings: list[ValidationFinding] = []
        restrictions: list[ValidationRestriction] = []
        missing_information: list[MissingInformation] = []

        if "CV02" not in criteria:
            return findings, restrictions, missing_information

        result_id = received_result.result_id
        context = request.nutritional_context
        food_facts = received_result.food_facts

        def add_missing_information(
            fact: str,
            code: str,
            message: str,
        ) -> None:
            findings.append(
                ValidationFinding(
                    criterion="CV02",
                    severity="missing_information",
                    code=code,
                    message=message,
                    source="direct_validation",
                    affected_result_id=result_id,
                )
            )

            missing_information.append(
                MissingInformation(
                    fact=fact,
                    reason=message,
                    affected_result_id=result_id,
                    required=True,
                )
            )

        registered_restrictions = (
            context.food_restrictions
            if context is not None
            else None
        )

        if registered_restrictions is None:
            add_missing_information(
                fact="food_restrictions",
                code="FOOD_RESTRICTIONS_UNKNOWN",
                message=(
                    "Registered food restrictions are unavailable."
                ),
            )

        if food_facts is None:
            add_missing_information(
                fact="food",
                code="CANDIDATE_FOOD_FACTS_MISSING",
                message=(
                    "Candidate food facts are required "
                    "to evaluate nutritional restrictions."
                ),
            )

            return findings, restrictions, missing_information

        if food_facts.name is None:
            add_missing_information(
                fact="food.name",
                code="CANDIDATE_FOOD_NAME_MISSING",
                message="The candidate food has not been identified.",
            )

        if registered_restrictions is None:
            return findings, restrictions, missing_information

        registered_allergies = {
            allergy.strip().casefold()
            for allergy in registered_restrictions.allergies
            if allergy.strip()
        }

        if not registered_allergies:
            return findings, restrictions, missing_information

        if not food_facts.ingredients:
            add_missing_information(
                fact="food.ingredients",
                code="FOOD_INGREDIENTS_UNVERIFIED",
                message=(
                    "Ingredient information is required "
                    "to evaluate registered allergies."
                ),
            )

        if food_facts.allergens is None:
            add_missing_information(
                fact="food.allergens",
                code="FOOD_ALLERGENS_UNKNOWN",
                message=(
                    "Allergen information is required "
                    "to evaluate registered allergies."
                ),
            )

        reported_food_items = [
            *([food_facts.name] if food_facts.name else []),
            *(food_facts.ingredients or []),
            *(food_facts.allergens or []),
        ]

        normalized_food_items = {
            item.strip().casefold()
            for item in reported_food_items
        }

        matching_allergens = sorted(
            registered_allergies.intersection(
                normalized_food_items,
            )
        )

        if matching_allergens:
            code = "DIRECT_ALLERGEN_CONFLICT"

            findings.append(
                ValidationFinding(
                    criterion="CV02",
                    severity="critical",
                    code=code,
                    message=(
                        "The candidate food contains an item "
                        "matching a registered allergy."
                    ),
                    source="direct_validation",
                    affected_result_id=result_id,
                    metadata={
                        "matching_allergens": matching_allergens,
                    },
                )
            )

            restrictions.append(
                ValidationRestriction(
                    code=code,
                    message=(
                        "Do not recommend the affected "
                        "candidate food."
                    ),
                    source="direct_validation",
                    affected_result_id=result_id,
                    blocking=True,
                )
            )

        return findings, restrictions, missing_information

    def _validate_normalized_food_restrictions(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest, criteria: list[ValidationCriterion]) -> tuple[
        list[ValidationFinding],
        list[ValidationRestriction],
    ]:
        """Validate normalized avoided and unavailable food names."""

        findings: list[ValidationFinding] = []
        restrictions: list[ValidationRestriction] = []

        if "CV02" not in criteria:
            return findings, restrictions

        context = request.nutritional_context
        food_facts = received_result.food_facts

        if (
            context is None
            or context.food_restrictions is None
            or food_facts is None
            or food_facts.name is None
        ):
            return findings, restrictions

        result_id = received_result.result_id

        candidate_name = (
            food_facts.name.strip().casefold()
        )

        registered_restrictions = (
            context.food_restrictions
        )

        restriction_groups = [
            (
                registered_restrictions.avoided_foods,
                "DIRECT_AVOIDED_FOOD_MATCH",
                "The candidate matches a registered avoided food.",
            ),
            (
                registered_restrictions.unavailable_foods,
                "DIRECT_UNAVAILABLE_FOOD_MATCH",
                "The candidate matches a registered unavailable food."
            ),
        ]

        for registered_foods, code, message in restriction_groups:

            normalized_foods = {
                food.strip().casefold()
                for food in registered_foods
                if food.strip()
            }

            if candidate_name not in normalized_foods:
                continue

            findings.append(
                ValidationFinding(
                    criterion="CV02",
                    severity="constraint",
                    code=code,
                    message=message,
                    source="direct_validation",
                    affected_result_id=result_id,
                    metadata={
                        "candidate_food": food_facts.name,
                        "normalized_food": candidate_name,
                    },
                )
            )

            restrictions.append(
                ValidationRestriction(
                    code=code,
                    message=(
                        "Do not recommend the affected "
                        "candidate food."
                    ),
                    source="direct_validation",
                    affected_result_id=result_id,
                    blocking=True
                )
            )

        return findings, restrictions

    def _can_execute_bayes(self, integrity_status: ValidationStatus | None, findings: list[ValidationFinding], restrictions: list[ValidationRestriction], missing_information: list[MissingInformation]) -> bool:
        """Determine whether probabilistic evaluation can proceed."""

        if integrity_status is not None:
            return False

        if any(
            finding.severity == "critical"
            for finding in findings
        ):
            return False

        if any(
            restriction.blocking
            for restriction in restrictions
        ):
            return False

        if any(
            information.required
            for information in missing_information
        ):
            return False

        return True

    def _derive_context_evidence(self, scenario_id: str, request: AnalysisValidationRequest) -> dict[str, bool]:
        """Derive Bayesian evidence from registered nutritional data."""

        if scenario_id not in self.BAYES_SCENARIO_EVIDENCE:
            raise ValueError(
                f"Unsupported Bayesian scenario: {scenario_id}"
            )

        if request.nutritional_context is None:
            return {}

        context_data = request.nutritional_context.model_dump(
            mode="python",
            exclude_none=True,
        )

        processor = EvidenceProcessor(scenario_id)

        return processor.from_context(context_data)

    def _prepare_bayes_request(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest, bayes_request: BayesReasoningRequirements, verified_signals: dict[str, bool] | None = None) -> tuple[
        BayesReasoningRequirements | None,
        list[ValidationFinding],
    ]:
        """Prepare a Bayesian request using supported evidence only."""

        scenario_id = bayes_request.scenario_id

        allowed_signals = self.BAYES_SCENARIO_EVIDENCE[
            scenario_id
        ]

        findings: list[ValidationFinding] = []

        derived_evidence = self._derive_context_evidence(
            scenario_id,
            request,
        )

        evidence = {
            key: value
            for key, value in (verified_signals or {}).items()
            if key in allowed_signals
            and type(value) is bool
        }

        # Registered nutritional data takes priority.
        evidence.update(derived_evidence)

        proposed_evidence = (
            bayes_request.evidence.model_dump(
                exclude_none=True,
            )
            if bayes_request.evidence is not None
            else {}
        )

        for key, value in proposed_evidence.items():
            if key not in allowed_signals:
                code = "BAYES_EVIDENCE_NOT_APPLICABLE"

                message = (
                    f"Evidence '{key}' is not applicable "
                    f"to scenario '{scenario_id}'."
                )

            elif key not in evidence:
                code = "BAYES_EVIDENCE_UNVERIFIED"

                message = (
                    f"Evidence '{key}' could not be verified."
                )

            elif evidence[key] != value:
                code = "BAYES_EVIDENCE_CONFLICT"

                message = (
                    f"Proposed evidence '{key}' conflicts "
                    "with supported evidence."
                )

            else:
                continue

            findings.append(
                ValidationFinding(
                    criterion="CV06",
                    severity="warning",
                    code=code,
                    message=message,
                    source="direct_validation",
                    affected_result_id=received_result.result_id,
                    metadata={
                        "scenario_id": scenario_id,
                        "evidence_id": key,
                    },
                )
            )

        if not evidence:
            findings.append(
                ValidationFinding(
                    criterion="CV07",
                    severity="missing_information",
                    code="BAYES_EVIDENCE_INSUFFICIENT",
                    message=(
                        "No supported evidence is available "
                        "for probabilistic evaluation."
                    ),
                    source="direct_validation",
                    affected_result_id=received_result.result_id,
                    metadata={
                        "scenario_id": scenario_id,
                    },
                )
            )

            return None, findings

        prepared_request = BayesReasoningRequirements(
            scenario_id=scenario_id,
            evidence=BayesEvidenceSignals(**evidence),
            context=None,
        )

        return prepared_request, findings

    def _build_verified_bayes_signals(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest, evaluation: EvaluationResult | None, findings: list[ValidationFinding], restrictions: list[ValidationRestriction], missing_information: list[MissingInformation]) -> dict[str, bool]:
        """Build supported Bayesian signals from validation outcomes."""

        signals: dict[str, bool] = {}

        context = request.nutritional_context
        food_facts = received_result.food_facts

        has_critical_findings = any(
            finding.severity == "critical"
            for finding in findings
        )

        has_blocking_restrictions = any(
            restriction.blocking
            for restriction in restrictions
        )

        has_required_missing_information = any(
            information.required
            for information in missing_information
        )

        if has_critical_findings or has_blocking_restrictions:
            signals["restrictions_ok"] = False

        if has_required_missing_information:
            signals["context_complete"] = False

        if (
            food_facts is not None
            and food_facts.calories_kcal is None
        ):
            signals["nutrition_data_available"] = False

        if any(
            finding.criterion == "CV06"
            and finding.code in {
                "BAYES_EVIDENCE_CONFLICT",
                "NUTRITIONAL_CONTEXT_INCONSISTENT",
                "NUTRITIONAL_CONTEXT_NONFINITE",
                "CANDIDATE_FOOD_NAME_CONFLICT",
                "CANDIDATE_CALORIE_CONFLICT",
                "VISION_FOOD_FACTS_CONFLICT",
            }
            for finding in findings
        ):
            signals["evidence_consistent"] = False

        preferences = (
            context.food_preferences
            if context is not None
            else None
        )

        if (
            evaluation is not None
            and food_facts is not None
            and food_facts.name is not None
            and preferences is not None
            and preferences.preferred_foods
        ):
            for rule_result in evaluation.rule_results:
                if rule_result.rule_id != "FOOD_003":
                    continue

                if rule_result.status == TruthValue.TRUE:
                    signals["preferred_food"] = True

                elif rule_result.status == TruthValue.FALSE:
                    signals["preferred_food"] = False

        return signals

    def _validate_applied_bayes_evidence(self, prepared_request: BayesReasoningRequirements, bayes_result: dict[str, Any]) -> bool:
        """Verify that Bayes applied exactly the prepared evidence."""

        if prepared_request.evidence is None:
            return False

        prepared_evidence = (
            prepared_request.evidence.model_dump(
                exclude_none=True,
            )
        )

        if not prepared_evidence:
            return False

        expected_evidence: list[str] = []

        for evidence_id, present in prepared_evidence.items():

            if type(present) is not bool:
                return False

            marker = (
                evidence_id
                if present
                else f"\u00ac{evidence_id}"
            )

            expected_evidence.append(marker)

        applied_evidence = bayes_result.get(
            "applied_evidence",
        )

        if not isinstance(applied_evidence, list):
            return False

        if not all(
            isinstance(evidence, str)
            for evidence in applied_evidence
        ):
            return False

        return (
            sorted(applied_evidence)
            == sorted(expected_evidence)
        )

    def _collect_bayes_preflight_conflicts(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest, verified_signals: dict[str, bool]) -> list[ValidationFinding]:
        """Identify evidence conflicts before Bayesian execution."""

        conflicts: list[ValidationFinding] = []

        for bayes_request in received_result.bayes_requests:

            try:
                _, preparation_findings = (
                    self._prepare_bayes_request(
                        received_result,
                        request,
                        bayes_request,
                        verified_signals,
                    )
                )

            except Exception:
                # Preparation errors are handled during
                # the controlled execution phase.
                continue

            conflicts.extend(
                finding
                for finding in preparation_findings
                if (
                    finding.code == "BAYES_EVIDENCE_CONFLICT"
                    and finding.metadata.get("evidence_id")
                    != "evidence_consistent"
                )
            )

        return self._consolidate_findings(conflicts)

    def _evaluate_bayes(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest, integrity_status: ValidationStatus | None, evaluation: EvaluationResult | None, findings: list[ValidationFinding], restrictions: list[ValidationRestriction], missing_information: list[MissingInformation]) -> tuple[
        list[dict[str, Any]],
        list[ValidationFinding],
    ]:
        """Execute supported Bayesian scenarios under controlled conditions."""

        bayes_results: list[dict[str, Any]] = []
        bayes_findings: list[ValidationFinding] = []

        if not received_result.bayes_requests:
            return bayes_results, bayes_findings

        if not self._can_execute_bayes(
            integrity_status,
            findings,
            restrictions,
            missing_information,
        ):
            return bayes_results, bayes_findings

        result_id = received_result.result_id

        # preliminary evidence generation.

        initial_signals = self._build_verified_bayes_signals(
            received_result,
            request,
            evaluation,
            findings,
            restrictions,
            missing_information,
        )

        # Detect conflicts before executing any scenario.

        preflight_conflicts = (
            self._collect_bayes_preflight_conflicts(
                received_result,
                request,
                initial_signals,
            )
        )

        # Generate a common set of verified signals.

        verified_signals = self._build_verified_bayes_signals(
            received_result,
            request,
            evaluation,
            [*findings, *preflight_conflicts],
            restrictions,
            missing_information,
        )

        for bayes_request in received_result.bayes_requests:
            scenario_id = bayes_request.scenario_id
            stored_result_index: int | None = None

            try:
                prepared_request, preparation_findings = (
                    self._prepare_bayes_request(
                        received_result,
                        request,
                        bayes_request,
                        verified_signals,
                    )
                )

                bayes_findings.extend(preparation_findings)

                if prepared_request is None:
                    continue

                nutritional_context = (
                    request.nutritional_context.model_copy(deep=True)
                    if request.nutritional_context is not None
                    else None
                )

                tool_result = self.bayes_tool.bayes_reasoning_query(
                    context=nutritional_context,
                    params=prepared_request,
                )

                if not isinstance(tool_result, dict):
                    raise TypeError(
                        "Invalid Bayesian tool response."
                    )

                bayes_result = tool_result.get("content")

                if not isinstance(bayes_result, dict):
                    raise TypeError(
                        "Invalid Bayesian result content."
                    )

                bayes_results.append(
                    deepcopy(bayes_result)
                )

                stored_result_index = len(bayes_results) - 1

                if bayes_result.get("safety_block") is True:
                    break

                if bayes_result.get("success") is False:
                    bayes_findings.append(
                        ValidationFinding(
                            criterion="CV07",
                            severity="warning",
                            code="BAYES_UNSUCCESSFUL_RESULT",
                            message=(
                                "The Bayesian tool reported "
                                "an unsuccessful evaluation."
                            ),
                            source="bayes",
                            affected_result_id=result_id,
                            metadata={
                                "scenario_id": scenario_id,
                            },
                        )
                    )

                    continue

                if (
                    bayes_result.get("success") is not True
                    or type(
                        bayes_result.get("safety_block")
                    ) is not bool
                    or bayes_result.get("scenario_id") != scenario_id
                ):
                    raise ValueError(
                        "Invalid Bayesian result contract."
                    )

                if not self._validate_applied_bayes_evidence(
                    prepared_request,
                    bayes_result,
                ):
                    raise ValueError(
                        "Applied Bayesian evidence does not "
                        "match the prepared evidence."
                    )

            except Exception as error:
                bayes_findings.append(
                    ValidationFinding(
                        criterion="CV07",
                        severity="warning",
                        code="BAYES_EXECUTION_ERROR",
                        message=(
                            "The probabilistic evaluation "
                            "could not be completed."
                        ),
                        source="bayes",
                        affected_result_id=result_id,
                        metadata={
                            "scenario_id": scenario_id,
                            "error_type": type(error).__name__,
                            "stored_result_index": stored_result_index,
                        },
                    )
                )

        return bayes_results, bayes_findings

    def _is_valid_bayes_result(self, bayes_result: dict[str, Any]) -> bool:
        """Validate the fields required for Bayesian interpretation."""

        scenario_id = bayes_result.get("scenario_id")
        confidence = bayes_result.get("confidence_level")
        decision = bayes_result.get("decision")
        ambiguous = bayes_result.get("ambiguous")
        applied_evidence = bayes_result.get("applied_evidence")
        posteriors = bayes_result.get("posteriors")
        most_probable = bayes_result.get("most_probable")

        if bayes_result.get("success") is not True:
            return False

        if bayes_result.get("safety_block") is not False:
            return False

        if (
            not isinstance(scenario_id, str)
            or scenario_id not in self.BAYES_SCENARIO_DECISIONS
        ):
            return False

        if confidence not in ("low", "medium", "high"):
            return False

        if (
            not isinstance(decision, str)
            or decision not in self.BAYES_SCENARIO_DECISIONS[
                scenario_id
            ]
        ):
            return False

        if type(ambiguous) is not bool:
            return False

        if not isinstance(applied_evidence, list):
            return False

        if not all(
            isinstance(evidence, str) and evidence.strip()
            for evidence in applied_evidence
        ):
            return False

        if not isinstance(posteriors, list) or not posteriors:
            return False

        probabilities: dict[str, float] = {}

        for posterior in posteriors:
            if not isinstance(posterior, dict):
                return False

            hypothesis_id = posterior.get("id")
            probability = posterior.get("probability")

            if (
                not isinstance(hypothesis_id, str)
                or not hypothesis_id.strip()
                or hypothesis_id in probabilities
            ):
                return False

            if (
                type(probability) not in (int, float)
                or not 0 <= probability <= 1
            ):
                return False

            probabilities[hypothesis_id] = probability

        rounding_tolerance = (
            len(probabilities) * 0.00005 + 1e-9
        )

        if abs(sum(probabilities.values()) - 1) > rounding_tolerance:
            return False

        if not isinstance(most_probable, dict):
            return False

        top_id = most_probable.get("hypothesis_id")
        top_probability = most_probable.get("probability")

        if not isinstance(top_id, str):
            return False

        if top_id not in probabilities:
            return False

        if type(top_probability) not in (int, float):
            return False

        if top_probability != probabilities[top_id]:
            return False

        if top_probability != max(probabilities.values()):
            return False

        return True

    def _process_bayes_results(self, received_result: ReceivedAgentResult, bayes_results: list[dict[str, Any]], execution_findings: list[ValidationFinding]) -> tuple[
        list[ValidationFinding],
        list[ValidationRestriction],
        list[ValidationObservation],
    ]:
        """Interpret Bayesian results and generate validation records."""

        findings: list[ValidationFinding] = []
        restrictions: list[ValidationRestriction] = []
        observations: list[ValidationObservation] = []

        result_id = received_result.result_id

        invalid_result_indices = {
            finding.metadata["stored_result_index"]
            for finding in execution_findings
            if finding.code == "BAYES_EXECUTION_ERROR"
            and type(
                finding.metadata.get("stored_result_index")
            ) is int
        }

        requested_scenarios = {
            bayes_request.scenario_id
            for bayes_request in received_result.bayes_requests
        }

        for index, bayes_result in enumerate(bayes_results):
            scenario_id = bayes_result.get("scenario_id")

            metadata = {
                "scenario_id": scenario_id,
                "result_index": index,
            }

            def add_finding(
                code: str,
                severity: FindingSeverity,
                message: str,
            ) -> None:
                findings.append(
                    ValidationFinding(
                        criterion="CV07",
                        severity=severity,
                        code=code,
                        message=message,
                        source="bayes",
                        affected_result_id=result_id,
                        metadata=deepcopy(metadata),
                    )
                )

            def add_observation(
                code: str,
                message: str,
            ) -> None:
                observations.append(
                    ValidationObservation(
                        code=code,
                        message=message,
                        source="bayes",
                        affected_result_id=result_id,
                    )
                )

            # Safety takes priority over probabilistic conclusions.
            if bayes_result.get("safety_block") is True:
                code = "BAYES_SAFETY_BLOCK"

                add_finding(
                    code,
                    "critical",
                    "Bayesian evaluation reported a safety block.",
                )

                restrictions.append(
                    ValidationRestriction(
                        code=code,
                        message=(
                            "Do not recommend the affected "
                            "candidate food."
                        ),
                        source="bayes",
                        affected_result_id=result_id,
                        blocking=True,
                    )
                )

                continue

            if bayes_result.get("success") is False:
                continue

            if (
                index in invalid_result_indices
                or not self._is_valid_bayes_result(bayes_result)
                or scenario_id not in requested_scenarios
            ):
                add_finding(
                    "BAYES_RESULT_INVALID",
                    "warning",
                    "The Bayesian result cannot be interpreted.",
                )

                continue

            confidence = bayes_result["confidence_level"]
            decision = bayes_result["decision"]
            ambiguous = bayes_result["ambiguous"]
            applied_evidence = bayes_result["applied_evidence"]

            metadata.update({
                "confidence_level": confidence,
                "decision": decision,
                "ambiguous": ambiguous,
                "applied_evidence": applied_evidence,
                "most_probable": bayes_result["most_probable"],
            })

            if not applied_evidence:
                code = "BAYES_NO_APPLIED_EVIDENCE"

                message = (
                    "Prior probabilities without applied evidence "
                    "must not support a recommendation."
                )

                add_finding(
                    code,
                    "missing_information",
                    message,
                )

                add_observation(code, message)

                continue

            if ambiguous:
                code = "BAYES_AMBIGUOUS_RESULT"

                message = (
                    "The Bayesian result is ambiguous "
                    "and requires further review."
                )

                add_finding(code, "warning", message)
                add_observation(code, message)

            confidence_severity: FindingSeverity = (
                "informational"
                if confidence == "high"
                else "warning"
            )

            confidence_code = (
                f"BAYES_{confidence.upper()}_CONFIDENCE"
            )

            confidence_message = (
                f"The Bayesian model reported "
                f"{confidence} confidence."
            )

            add_finding(
                confidence_code,
                confidence_severity,
                confidence_message,
            )

            add_observation(
                confidence_code,
                confidence_message,
            )

            if decision == "do_not_recommend":
                code = "BAYES_NEGATIVE_RECOMMENDATION"

                message = (
                    "The probabilistic result does not "
                    "support the candidate recommendation."
                )

                add_finding(code, "constraint", message)

                restrictions.append(
                    ValidationRestriction(
                        code=code,
                        message=(
                            "Do not use this probabilistic result "
                            "as favorable recommendation evidence."
                        ),
                        source="bayes",
                        affected_result_id=result_id,
                        blocking=False,
                    )
                )

            elif decision == "request_more_context":
                code = "BAYES_ADDITIONAL_CONTEXT_REQUIRED"

                message = (
                    "Additional context is needed to support "
                    "the probabilistic conclusion."
                )

                add_finding(
                    code,
                    "missing_information",
                    message,
                )

                add_observation(code, message)

            elif decision in {
                "recommend_with_caution",
                "accept_with_review",
            }:
                code = "BAYES_REVIEW_REQUIRED"

                message = (
                    "The probabilistic recommendation "
                    "requires additional review."
                )

                add_finding(code, "warning", message)
                add_observation(code, message)

            else:
                code = "BAYES_SUGGESTED_DECISION"

                message = (
                    f"The Bayesian model suggests '{decision}'."
                )

                add_finding(code, "informational", message)
                add_observation(code, message)

            limitation_code = "BAYES_MODEL_LIMITATION"

            limitation_message = (
                "Model probabilities are based on assumptions "
                "that require empirical validation."
            )

            add_finding(
                limitation_code,
                "warning",
                limitation_message,
            )

            add_observation(
                limitation_code,
                limitation_message,
            )

        return findings, restrictions, observations

    def _validate_context_consistency(self, received_result: ReceivedAgentResult, request: AnalysisValidationRequest, criteria: list[ValidationCriterion]) -> tuple[
        list[ValidationFinding],
        list[MissingInformation],
    ]:
        """Detect inconsistent nutritional context values."""

        findings: list[ValidationFinding] = []
        missing_information: list[MissingInformation] = []

        context = request.nutritional_context

        if context is None or "CV03" not in criteria:
            return findings, missing_information

        result_id = received_result.result_id

        for nutrient, fields in self.NUTRIENT_CONTEXT_FIELDS.items():
            target_field, value_field, tolerance = fields

            target = getattr(
                context.goals,
                target_field,
                None,
            )

            consumed = getattr(
                context.current_consumption,
                value_field,
                None,
            )

            remaining = getattr(
                context.remaining_nutrients,
                value_field,
                None,
            )

            values = {
                f"goals.{target_field}": target,
                f"current_consumption.{value_field}": consumed,
                f"remaining_nutrients.{value_field}": remaining,
            }

            invalid_fields = [
                field
                for field, value in values.items()
                if value is not None
                and not isfinite(value)
            ]

            if invalid_fields:
                message = (
                    f"Non-finite nutritional values were "
                    f"detected for '{nutrient}'."
                )

                findings.append(
                    ValidationFinding(
                        criterion="CV06",
                        severity="warning",
                        code="NUTRITIONAL_CONTEXT_NONFINITE",
                        message=message,
                        source="direct_validation",
                        affected_result_id=result_id,
                        metadata={
                            "nutrient": nutrient,
                            "invalid_fields": invalid_fields,
                        },
                    )
                )

                for field in invalid_fields:
                    missing_information.append(
                        MissingInformation(
                            fact=field,
                            reason=(
                                "A valid finite nutritional "
                                "value is required."
                            ),
                            affected_result_id=result_id,
                            required=True,
                        )
                    )

                continue

            if (
                target is None
                or consumed is None
                or remaining is None
            ):
                continue

            expected_remaining = max(
                target - consumed,
                0.0,
            )

            values_consistent = isclose(
                remaining,
                expected_remaining,
                rel_tol=0.0,
                abs_tol=tolerance,
            )

            goal_status_consistent = (
                (remaining > 0)
                == (expected_remaining > 0)
            )

            if values_consistent and goal_status_consistent:
                continue

            message = (
                f"Inconsistent nutritional context "
                f"detected for '{nutrient}'."
            )

            findings.append(
                ValidationFinding(
                    criterion="CV06",
                    severity="warning",
                    code="NUTRITIONAL_CONTEXT_INCONSISTENT",
                    message=message,
                    source="direct_validation",
                    affected_result_id=result_id,
                    metadata={
                        "nutrient": nutrient,
                        "target": target,
                        "consumed": consumed,
                        "reported_remaining": remaining,
                        "expected_remaining": expected_remaining,
                        "tolerance": tolerance,
                        "goal_status_consistent": goal_status_consistent,
                    },
                )
            )

            missing_information.append(
                MissingInformation(
                    fact=f"remaining_nutrients.{value_field}",
                    reason=(
                        "The target, current consumption and "
                        "remaining value must be reconciled."
                    ),
                    affected_result_id=result_id,
                    required=True,
                )
            )

        return findings, missing_information

    def _validate_received_content(self, received_result: ReceivedAgentResult) -> tuple[
        list[ValidationFinding],
        list[MissingInformation],
    ]:
        """Validate the sufficiency and consistency of received content."""

        findings: list[ValidationFinding] = []
        missing_information: list[MissingInformation] = []

        payload = received_result.payload
        result_id = received_result.result_id
        source_agent = received_result.source_agent.casefold()
        food_facts = received_result.food_facts

        def add_issue(
            criterion: ValidationCriterion,
            code: str,
            fact: str,
            message: str,
        ) -> None:
            severity: FindingSeverity = (
                "warning"
                if criterion == "CV06"
                else "missing_information"
            )

            findings.append(
                ValidationFinding(
                    criterion=criterion,
                    severity=severity,
                    code=code,
                    message=message,
                    source="direct_validation",
                    affected_result_id=result_id,
                )
            )

            missing_information.append(
                MissingInformation(
                    fact=fact,
                    reason=message,
                    affected_result_id=result_id,
                    required=True,
                )
            )

        if source_agent == "knowledge":
            answer = payload.get("answer")
            sources = payload.get("sources")

            if not isinstance(answer, str) or not answer.strip():
                add_issue(
                    "CV05",
                    "KNOWLEDGE_ANSWER_MISSING",
                    "payload.answer",
                    "The documentary answer is unavailable.",
                )

            if (
                not isinstance(sources, list)
                or not sources
                or not all(
                    isinstance(source, dict) and bool(source)
                    for source in sources
                )
            ):
                add_issue(
                    "CV05",
                    "KNOWLEDGE_SOURCES_MISSING",
                    "payload.sources",
                    "Supporting documentary sources are unavailable.",
                )

        elif source_agent == "vision":
            try:
                vision_result = VisionToolResult.model_validate(
                    payload,
                )

            except ValidationError:
                add_issue(
                    "CV05",
                    "INVALID_VISION_CONTENT",
                    "payload",
                    "The received vision content is invalid.",
                )

                return findings, missing_information

            if not vision_result.predictions:
                add_issue(
                    "CV05",
                    "VISION_PREDICTIONS_MISSING",
                    "payload.predictions",
                    "No food predictions are available.",
                )

            elif any(
                not prediction.food.strip()
                or not isfinite(prediction.score)
                for prediction in vision_result.predictions
            ):
                add_issue(
                    "CV05",
                    "INVALID_VISION_PREDICTIONS",
                    "payload.predictions",
                    "One or more food predictions are invalid.",
                )

            elif (
                vision_result.success is True
                and vision_result.status == "identified"
                and food_facts is not None
                and food_facts.name is not None
            ):
                predicted_foods = {
                    prediction.food.strip().casefold()
                    for prediction in vision_result.predictions
                }

                candidate_name = (
                    food_facts.name.strip().casefold()
                )

                if candidate_name not in predicted_foods:
                    add_issue(
                        "CV06",
                        "VISION_FOOD_FACTS_CONFLICT",
                        "food.name",
                        "The candidate food facts do not "
                        "match any received vision prediction.",
                    )

        elif (
            source_agent == "planner"
            and "candidate_food" in payload
        ):
            candidate_name = payload.get("candidate_food")

            if (
                not isinstance(candidate_name, str)
                or not candidate_name.strip()
            ):
                add_issue(
                    "CV05",
                    "CANDIDATE_CONTENT_MISSING",
                    "payload.candidate_food",
                    "The candidate food is not properly identified.",
                )

            elif (
                food_facts is not None
                and food_facts.name is not None
                and candidate_name.strip().casefold()
                != food_facts.name.strip().casefold()
            ):
                add_issue(
                    "CV06",
                    "CANDIDATE_FOOD_NAME_CONFLICT",
                    "food.name",
                    "The candidate food name conflicts "
                    "with the reported food facts.",
                )

            if "estimated_calories_kcal" in payload:
                reported_calories = payload[
                    "estimated_calories_kcal"
                ]

                if (
                    type(reported_calories) not in (int, float)
                    or not isfinite(reported_calories)
                    or reported_calories < 0
                ):
                    add_issue(
                        "CV05",
                        "INVALID_REPORTED_CALORIES",
                        "payload.estimated_calories_kcal",
                        "The reported calorie value is invalid.",
                    )

                elif (
                    food_facts is None
                    or food_facts.calories_kcal is None
                ):
                    add_issue(
                        "CV05",
                        "CANDIDATE_CALORIE_FACT_MISSING",
                        "food.calories_kcal",
                        "Candidate calorie facts are required "
                        "to compare the reported estimate.",
                    )

                elif not isclose(
                    reported_calories,
                    food_facts.calories_kcal,
                    rel_tol=0.0,
                    abs_tol=1.0,
                ):
                    add_issue(
                        "CV06",
                        "CANDIDATE_CALORIE_CONFLICT",
                        "food.calories_kcal",
                        "The reported calorie estimate conflicts "
                        "with the candidate food facts.",
                    )

        else:
            add_issue(
                "CV05",
                "UNSUPPORTED_RESULT_CONTENT",
                "payload",
                "The received content cannot be validated "
                "using a recognized result contract.",
            )

        return findings, missing_information

    def _consolidate_findings(self, findings: list[ValidationFinding]) -> list[ValidationFinding]:
        """Remove duplicate findings while preserving traceability."""

        consolidated: list[ValidationFinding] = []

        for finding in findings:
            if finding not in consolidated:
                consolidated.append(
                    finding.model_copy(deep=True)
                )

        return consolidated

    def _consolidate_restrictions(self, restrictions: list[ValidationRestriction]) -> list[ValidationRestriction]:
        """Consolidate restrictions without weakening blocking conditions."""

        consolidated: dict[
            tuple[str, str, str],
            ValidationRestriction,
        ] = {}

        for restriction in restrictions:
            key = (
                restriction.affected_result_id,
                restriction.code,
                restriction.source,
            )

            existing = consolidated.get(key)

            if existing is None:
                consolidated[key] = restriction.model_copy(
                    deep=True,
                )

                continue

            if restriction.blocking and not existing.blocking:
                consolidated[key] = restriction.model_copy(
                    deep=True,
                )

        return list(consolidated.values())

    def _consolidate_observations(self, observations: list[ValidationObservation]) -> list[ValidationObservation]:
        """Remove duplicate observations while preserving relevant details."""

        consolidated: list[ValidationObservation] = []

        for observation in observations:
            if observation not in consolidated:
                consolidated.append(
                    observation.model_copy(deep=True)
                )

        return consolidated

    def _consolidate_missing_information(self, missing_information: list[MissingInformation]) -> list[MissingInformation]:
        """Merge missing facts and preserve mandatory requirements."""

        consolidated: dict[
            tuple[str, str],
            MissingInformation,
        ] = {}

        reasons: dict[
            tuple[str, str],
            list[str],
        ] = {}

        for information in missing_information:
            key = (
                information.affected_result_id,
                information.fact,
            )

            existing = consolidated.get(key)

            if existing is None:
                consolidated[key] = information.model_copy(
                    deep=True,
                )

                reasons[key] = [information.reason]

                continue

            if information.reason not in reasons[key]:
                reasons[key].append(information.reason)

            consolidated[key] = existing.model_copy(
                update={
                    "required": (
                        existing.required
                        or information.required
                    ),
                },
                deep=True,
            )

        return [
            information.model_copy(
                update={
                    "reason": " | ".join(reasons[key]),
                },
                deep=True,
            )
            for key, information in consolidated.items()
        ]

    def _consolidate_validation_records(self, findings: list[ValidationFinding], restrictions: list[ValidationRestriction], observations: list[ValidationObservation], missing_information: list[MissingInformation]) -> tuple[
        list[ValidationFinding],
        list[ValidationRestriction],
        list[ValidationObservation],
        list[MissingInformation],
    ]:
        """Consolidate all records before determining validation status."""

        return (
            self._consolidate_findings(findings),
            self._consolidate_restrictions(restrictions),
            self._consolidate_observations(observations),
            self._consolidate_missing_information(
                missing_information,
            ),
        )

    def _determine_validation_status(self, integrity_status: ValidationStatus | None, findings: list[ValidationFinding], restrictions: list[ValidationRestriction], missing_information: list[MissingInformation], bayes_results: list[dict[str, Any]], *, required_evaluation_failed: bool = False) -> ValidationStatus:
        """Determine the individual validation status by priority."""

        # Priority 1: Critical findings and blocking restrictions.

        has_critical_findings = any(
            finding.severity == "critical"
            for finding in findings
        )

        has_blocking_restrictions = any(
            restriction.blocking
            for restriction in restrictions
        )

        has_bayesian_safety_block = any(
            result.get("safety_block") is True
            for result in bayes_results
        )

        if (
            integrity_status == "blocked"
            or has_critical_findings
            or has_blocking_restrictions
            or has_bayesian_safety_block
        ):
            return "blocked"

        # Priority 2: Integrity and mandatory evaluation failures.

        if (
            integrity_status == "error"
            or required_evaluation_failed
        ):
            return "error"

        # Priority 3: Insufficient or contradictory information.

        has_required_missing_information = any(
            information.required
            for information in missing_information
        )

        has_unrecognized_status = any(
            finding.code == "UNRECOGNIZED_AGENT_STATUS"
            for finding in findings
        )

        if (
            integrity_status == "insufficient_information"
            or has_required_missing_information
            or has_unrecognized_status
        ):
            return "insufficient_information"

        # Priority 4: Non-blocking validation issues.

        has_warning_findings = any(
            finding.severity in {
                "warning",
                "constraint",
                "missing_information",
            }
            for finding in findings
        )

        if (
            integrity_status == "approved_with_warnings"
            or has_warning_findings
            or restrictions
            or missing_information
        ):
            return "approved_with_warnings"

        # Priority 5: No unresolved validation conditions.

        return "approved"