import unittest

from copy import deepcopy

from pydantic import ValidationError

from app.ai_module.agents.analysis_validation.models import (
    CandidateFoodFacts,
    ReceivedAgentResult,
    AnalysisValidationRequest,
    ValidationFinding,
    ValidationRestriction,
    ValidationObservation,
    MissingInformation,
    ValidatedAgentResult,
    AnalysisValidationResult,
    derive_overall_status,
)

from tests.analysis_validation.fixtures import (
    build_knowledge_result,
    build_planner_result,
    build_validation_request,
    build_validated_result,
    build_validation_response,
)


class CandidateFoodFactsTests(unittest.TestCase):
    """Test structured food information contracts."""

    def test_valid_food_facts(self):

        facts = CandidateFoodFacts(
            name="Oatmeal",
            ingredients=["Oats"],
            allergens=[],
            calories_kcal=350,
            data_source="database",
        )

        self.assertEqual(facts.name, "Oatmeal")
        self.assertEqual(facts.ingredients, ["Oats"])
        self.assertEqual(facts.allergens, [])
        self.assertEqual(facts.calories_kcal, 350)

    def test_optional_food_facts(self):

        facts = CandidateFoodFacts()

        self.assertIsNone(facts.name)
        self.assertIsNone(facts.ingredients)
        self.assertIsNone(facts.allergens)
        self.assertIsNone(facts.calories_kcal)
        self.assertIsNone(facts.data_source)

    def test_zero_calorie_value(self):

        facts = CandidateFoodFacts(
            calories_kcal=0,
        )

        self.assertEqual(facts.calories_kcal, 0)

    def test_invalid_calorie_values(self):

        invalid_values = [
            -1,
            float("nan"),
            float("inf"),
            float("-inf"),
        ]

        for value in invalid_values:

            with self.subTest(value=value):

                with self.assertRaises(ValidationError):

                    CandidateFoodFacts(
                        calories_kcal=value,
                    )

    def test_empty_food_name_rejected(self):

        with self.assertRaises(ValidationError):

            CandidateFoodFacts(name=" ")

    def test_empty_ingredient_rejected(self):

        with self.assertRaises(ValidationError):

            CandidateFoodFacts(
                ingredients=["Oats", " "],
            )

    def test_empty_allergen_rejected(self):

        with self.assertRaises(ValidationError):

            CandidateFoodFacts(
                allergens=[""],
            )

    def test_extra_fields_rejected(self):

        with self.assertRaises(ValidationError):

            CandidateFoodFacts.model_validate({
                "name": "Oatmeal",
                "unsupported_field": True,
            })


class ReceivedAgentResultTests(unittest.TestCase):
    """Test received agent result contracts."""

    def test_valid_received_result(self):

        result = build_planner_result()

        self.assertIsInstance(
            result,
            ReceivedAgentResult,
        )

        self.assertEqual(
            result.source_agent,
            "planner",
        )

        self.assertIsNotNone(
            result.food_facts,
        )

    def test_optional_food_facts(self):

        result = build_knowledge_result()

        self.assertIsNone(result.food_facts)
        self.assertEqual(result.bayes_requests, [])

    def test_empty_result_identifier_rejected(self):

        with self.assertRaises(ValidationError):

            ReceivedAgentResult(
                result_id=" ",
                source_agent="planner",
                payload={},
            )

    def test_empty_source_agent_rejected(self):

        with self.assertRaises(ValidationError):

            ReceivedAgentResult(
                result_id="result_01",
                source_agent=" ",
                payload={},
            )

    def test_invalid_payload_rejected(self):

        with self.assertRaises(ValidationError):

            ReceivedAgentResult(
                result_id="result_01",
                source_agent="planner",
                payload="Invalid payload.",
            )

    def test_valid_bayesian_request(self):

        result = build_planner_result(
            bayes_requests=[
                {
                    "scenario_id": "nutritional_priority",
                },
            ],
        )

        self.assertEqual(
            len(result.bayes_requests),
            1,
        )

        self.assertEqual(
            result.bayes_requests[0].scenario_id,
            "nutritional_priority",
        )

    def test_invalid_bayesian_scenario_rejected(self):

        with self.assertRaises(ValidationError):

            build_planner_result(
                bayes_requests=[
                    {
                        "scenario_id": "unsupported_scenario",
                    },
                ],
            )


class AnalysisValidationRequestTests(unittest.TestCase):
    """Test analysis and validation request contracts."""

    def test_valid_request(self):

        request = build_validation_request([
            build_knowledge_result("result_01"),
            build_planner_result("result_02"),
        ])

        self.assertIsInstance(
            request,
            AnalysisValidationRequest,
        )

        self.assertEqual(
            len(request.results),
            2,
        )

        self.assertIsNotNone(
            request.nutritional_context,
        )

    def test_request_without_context(self):

        request = build_validation_request(
            [build_knowledge_result()],
            use_default_context=False,
        )

        self.assertIsNone(
            request.nutritional_context,
        )

    def test_empty_query_rejected(self):

        with self.assertRaises(ValidationError):

            build_validation_request(
                [build_knowledge_result()],
                query=" ",
            )

    def test_empty_results_rejected(self):

        with self.assertRaises(ValidationError):

            build_validation_request([])

    def test_duplicate_result_identifiers_rejected(self):

        with self.assertRaises(ValidationError):

            build_validation_request([
                build_knowledge_result("result_01"),
                build_planner_result("result_01"),
            ])

    def test_request_data_isolation(self):

        result = build_planner_result()

        original_result = deepcopy(
            result.model_dump(),
        )

        request = build_validation_request([
            result,
        ])

        request.results[0].payload[
            "candidate_food"
        ] = "Modified food"

        self.assertEqual(
            result.model_dump(),
            original_result,
        )

    def test_json_serialization(self):

        request = build_validation_request([
            build_knowledge_result(),
        ])

        restored = (
            AnalysisValidationRequest.model_validate_json(
                request.model_dump_json(),
            )
        )

        self.assertEqual(restored, request)


class ValidationRecordTests(unittest.TestCase):
    """Test findings, restrictions and information records."""

    def test_valid_finding(self):

        finding = ValidationFinding(
            criterion="CV02",
            severity="critical",
            code="DIRECT_ALLERGEN_CONFLICT",
            message="A registered allergen was identified.",
            source="direct_validation",
            affected_result_id="result_01",
        )

        self.assertEqual(
            finding.severity,
            "critical",
        )

        self.assertEqual(
            finding.metadata,
            {},
        )

    def test_invalid_validation_criterion(self):

        with self.assertRaises(ValidationError):

            ValidationFinding(
                criterion="CV99",
                severity="warning",
                code="CONTROLLED_FINDING",
                message="Controlled finding.",
                source="direct_validation",
                affected_result_id="result_01",
            )

    def test_invalid_finding_severity(self):

        with self.assertRaises(ValidationError):

            ValidationFinding(
                criterion="CV02",
                severity="unsupported",
                code="CONTROLLED_FINDING",
                message="Controlled finding.",
                source="direct_validation",
                affected_result_id="result_01",
            )

    def test_invalid_finding_source(self):

        with self.assertRaises(ValidationError):

            ValidationFinding(
                criterion="CV02",
                severity="warning",
                code="CONTROLLED_FINDING",
                message="Controlled finding.",
                source="unsupported",
                affected_result_id="result_01",
            )

    def test_valid_restriction(self):

        restriction = ValidationRestriction(
            code="FOOD_UNAVAILABLE",
            message="The candidate is unavailable.",
            source="rules",
            affected_result_id="result_01",
            blocking=True,
        )

        self.assertTrue(
            restriction.blocking,
        )

    def test_valid_observation(self):

        observation = ValidationObservation(
            code="PREFERRED_FOOD_MATCH",
            message="The candidate matches food preferences.",
            source="rules",
            affected_result_id="result_01",
        )

        self.assertEqual(
            observation.code,
            "PREFERRED_FOOD_MATCH",
        )

    def test_required_information(self):

        information = MissingInformation(
            fact="food.ingredients",
            reason="Required for allergy validation.",
            affected_result_id="result_01",
            required=True,
        )

        self.assertTrue(
            information.required,
        )

    def test_optional_information(self):

        information = MissingInformation(
            fact="food.calories_kcal",
            reason="Additional nutritional information.",
            affected_result_id="result_01",
            required=False,
        )

        self.assertFalse(
            information.required,
        )


class ValidatedAgentResultTests(unittest.TestCase):
    """Test individual validation status consistency."""

    def setUp(self):

        self.critical_finding = {
            "criterion": "CV02",
            "severity": "critical",
            "code": "DIRECT_ALLERGEN_CONFLICT",
            "message": "Registered allergen detected.",
            "source": "direct_validation",
            "affected_result_id": "result_01",
        }

        self.warning_finding = {
            "criterion": "CV07",
            "severity": "warning",
            "code": "BAYES_LOW_CONFIDENCE",
            "message": "Low probabilistic confidence.",
            "source": "bayes",
            "affected_result_id": "result_01",
        }

        self.blocking_restriction = {
            "code": "FOOD_UNAVAILABLE",
            "message": "The candidate is unavailable.",
            "source": "rules",
            "affected_result_id": "result_01",
            "blocking": True,
        }

        self.required_information = {
            "fact": "food.ingredients",
            "reason": "Required for allergy validation.",
            "affected_result_id": "result_01",
            "required": True,
        }

    def test_supported_validation_statuses(self):

        statuses = [
            "approved",
            "approved_with_warnings",
            "insufficient_information",
            "blocked",
            "error",
        ]

        for status in statuses:

            with self.subTest(status=status):

                result = build_validated_result(
                    status=status,
                )

                self.assertEqual(
                    result.status,
                    status,
                )

    def test_unsupported_status_rejected(self):

        with self.assertRaises(ValidationError):

            build_validated_result(
                status="unsupported",
            )

    def test_critical_finding_requires_blocked_status(self):

        with self.assertRaises(ValidationError):

            build_validated_result(
                status="approved",
                overrides={
                    "findings": [
                        self.critical_finding,
                    ],
                },
            )

    def test_blocked_critical_finding_accepted(self):

        result = build_validated_result(
            status="blocked",
            overrides={
                "findings": [
                    self.critical_finding,
                ],
            },
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

    def test_blocking_restriction_requires_blocked_status(self):

        with self.assertRaises(ValidationError):

            build_validated_result(
                status="approved_with_warnings",
                overrides={
                    "restrictions": [
                        self.blocking_restriction,
                    ],
                },
            )

    def test_warning_cannot_have_approved_status(self):

        with self.assertRaises(ValidationError):

            build_validated_result(
                status="approved",
                overrides={
                    "findings": [
                        self.warning_finding,
                    ],
                },
            )

    def test_warning_status_accepted(self):

        result = build_validated_result(
            status="approved_with_warnings",
            overrides={
                "findings": [
                    self.warning_finding,
                ],
            },
        )

        self.assertEqual(
            result.status,
            "approved_with_warnings",
        )

    def test_required_information_prevents_approval(self):

        for status in [
            "approved",
            "approved_with_warnings",
        ]:

            with self.subTest(status=status):

                with self.assertRaises(ValidationError):

                    build_validated_result(
                        status=status,
                        overrides={
                            "missing_information": [
                                self.required_information,
                            ],
                        },
                    )

    def test_insufficient_information_status_accepted(self):

        result = build_validated_result(
            status="insufficient_information",
            overrides={
                "missing_information": [
                    self.required_information,
                ],
            },
        )

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

    def test_mismatched_finding_identifier_rejected(self):

        finding = {
            **self.warning_finding,
            "affected_result_id": "result_02",
        }

        with self.assertRaises(ValidationError):

            build_validated_result(
                status="approved_with_warnings",
                overrides={
                    "findings": [finding],
                },
            )

    def test_mismatched_restriction_identifier_rejected(self):

        restriction = {
            **self.blocking_restriction,
            "affected_result_id": "result_02",
        }

        with self.assertRaises(ValidationError):

            build_validated_result(
                status="blocked",
                overrides={
                    "restrictions": [restriction],
                },
            )

    def test_mismatched_information_identifier_rejected(self):

        information = {
            **self.required_information,
            "affected_result_id": "result_02",
        }

        with self.assertRaises(ValidationError):

            build_validated_result(
                status="insufficient_information",
                overrides={
                    "missing_information": [information],
                },
            )

    def test_bayesian_safety_block_prevents_approval(self):

        with self.assertRaises(ValidationError):

            build_validated_result(
                status="approved_with_warnings",
                overrides={
                    "bayes_results": [
                        {
                            "safety_block": True,
                        },
                    ],
                },
            )

    def test_bayesian_safety_block_accepted(self):

        result = build_validated_result(
            status="blocked",
            overrides={
                "bayes_results": [
                    {
                        "safety_block": True,
                    },
                ],
            },
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

    def test_json_serialization(self):

        result = build_validated_result(
            status="approved_with_warnings",
            overrides={
                "findings": [
                    self.warning_finding,
                ],
            },
        )

        restored = (
            ValidatedAgentResult.model_validate_json(
                result.model_dump_json(),
            )
        )

        self.assertEqual(restored, result)


class OverallValidationStatusTests(unittest.TestCase):
    """Test aggregation of individual validation statuses."""

    def test_overall_status_combinations(self):

        test_cases = [
            (
                ["approved", "approved"],
                "approved",
            ),
            (
                ["approved", "approved_with_warnings"],
                "approved_with_warnings",
            ),
            (
                ["approved", "blocked"],
                "approved_with_warnings",
            ),
            (
                ["approved", "error"],
                "approved_with_warnings",
            ),
            (
                ["approved", "insufficient_information"],
                "approved_with_warnings",
            ),
            (
                ["approved_with_warnings", "blocked"],
                "approved_with_warnings",
            ),
            (
                ["blocked", "blocked"],
                "blocked",
            ),
            (
                ["blocked", "insufficient_information"],
                "insufficient_information",
            ),
            (
                ["error", "blocked"],
                "error",
            ),
            (
                ["error", "insufficient_information"],
                "error",
            ),
        ]

        for statuses, expected in test_cases:

            with self.subTest(statuses=statuses):

                results = [
                    build_validated_result(
                        result_id=f"result_{index}",
                        status=status,
                    )
                    for index, status in enumerate(
                        statuses,
                        start=1,
                    )
                ]

                self.assertEqual(
                    derive_overall_status(results),
                    expected,
                )

    def test_empty_status_collection_rejected(self):

        with self.assertRaises(ValueError):

            derive_overall_status([])


class AnalysisValidationResultTests(unittest.TestCase):
    """Test overall validation response contracts."""

    def test_valid_validation_response(self):

        response = build_validation_response([
            build_validated_result("result_01"),
            build_validated_result("result_02"),
        ])

        self.assertIsInstance(
            response,
            AnalysisValidationResult,
        )

        self.assertEqual(
            response.status,
            "approved",
        )

        self.assertEqual(
            len(response.results),
            2,
        )

    def test_inconsistent_overall_status_rejected(self):

        with self.assertRaises(ValidationError):

            AnalysisValidationResult(
                query="Evaluate nutritional information.",
                status="approved",
                summary="Controlled validation response.",
                results=[
                    build_validated_result(
                        status="blocked",
                    ),
                ],
            )

    def test_duplicate_result_identifiers_rejected(self):

        with self.assertRaises(ValidationError):

            build_validation_response([
                build_validated_result("result_01"),
                build_validated_result("result_01"),
            ])

    def test_empty_validation_results_rejected(self):

        with self.assertRaises(ValidationError):

            AnalysisValidationResult(
                query="Evaluate nutritional information.",
                status="approved",
                summary="Controlled validation response.",
                results=[],
            )

    def test_response_data_isolation(self):

        result = build_validated_result()

        original_result = deepcopy(
            result.model_dump(),
        )

        response = build_validation_response([
            result,
        ])

        response.results[0].summary = (
            "Modified validation summary."
        )

        self.assertEqual(
            result.model_dump(),
            original_result,
        )

    def test_json_serialization(self):

        response = build_validation_response([
            build_validated_result(
                result_id="result_01",
                status="approved",
            ),
            build_validated_result(
                result_id="result_02",
                status="blocked",
            ),
        ])

        restored = (
            AnalysisValidationResult.model_validate_json(
                response.model_dump_json(),
            )
        )

        self.assertEqual(restored, response)


if __name__ == "__main__":

    unittest.main()