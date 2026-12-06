import unittest

from copy import deepcopy
from unittest.mock import patch

from app.ai_module.agents.analysis_validation.agent import (
    AnalysisValidationAgent,
)

from tests.analysis_validation.fixtures import (
    DEFAULT_SESSION_ID,
    build_nutritional_context,
    build_knowledge_result,
    build_planner_result,
    build_vision_result,
    build_validation_request,
    build_handling_request,
)


class DirectValidationTests(unittest.TestCase):
    """Test result integrity, data sufficiency and consistency."""

    def setUp(self):

        self.agent = AnalysisValidationAgent(
            session_id=DEFAULT_SESSION_ID,
        )

    def validate_result(
        self,
        received_result,
        context_overrides=None,
        use_default_context=True,
    ):

        context = (
            build_nutritional_context(
                overrides=context_overrides,
            )
            if use_default_context
            else None
        )

        request = build_validation_request(
            results=[received_result],
            nutritional_context=context,
            use_default_context=use_default_context,
        )

        response = self.agent.run(request)

        self.assertEqual(
            len(response.results),
            1,
        )

        return response.results[0]

    def get_finding_codes(self, result):

        return {
            finding.code
            for finding in result.findings
        }

    def assert_finding(
        self,
        result,
        code,
        criterion=None,
    ):

        findings = [
            finding
            for finding in result.findings
            if finding.code == code
            and (
                criterion is None
                or finding.criterion == criterion
            )
        ]

        self.assertTrue(
            findings,
            msg=f"Expected finding not found: {code}",
        )

        for finding in findings:

            self.assertEqual(
                finding.affected_result_id,
                result.result_id,
            )

            self.assertEqual(
                finding.source,
                "direct_validation",
            )


    # GROUP 1: RESULT INTEGRITY

    def test_empty_result_payload(self):

        received = build_knowledge_result()
        received.payload.clear()

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "error",
        )

        self.assert_finding(
            result,
            "EMPTY_AGENT_RESULT",
        )

    def test_agent_status_conditions(self):

        test_cases = [
            (
                "error",
                "error",
                "AGENT_EXECUTION_ERROR",
            ),
            (
                "no_information",
                "insufficient_information",
                "AGENT_INFORMATION_UNAVAILABLE",
            ),
            (
                "uncertain",
                "insufficient_information",
                "UNCERTAIN_AGENT_RESULT",
            ),
        ]

        for status, expected_status, code in test_cases:

            with self.subTest(status=status):

                received = build_knowledge_result(
                    status=status,
                )

                result = self.validate_result(received)

                self.assertEqual(
                    result.status,
                    expected_status,
                )

                self.assert_finding(
                    result,
                    code,
                )

    def test_invalid_success_indicator(self):

        for value in ["true", 1, None]:

            with self.subTest(value=value):

                received = build_knowledge_result(
                    payload_overrides={
                        "success": value,
                    },
                )

                result = self.validate_result(received)

                self.assertEqual(
                    result.status,
                    "error",
                )

                self.assert_finding(
                    result,
                    "INVALID_SUCCESS_INDICATOR",
                )

    def test_invalid_result_status(self):

        received = build_knowledge_result(
            payload_overrides={
                "status": 123,
            },
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "error",
        )

        self.assert_finding(
            result,
            "INVALID_RESULT_STATUS",
        )

    def test_unrecognized_result_status(self):

        received = build_knowledge_result(
            status="unsupported_status",
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_finding(
            result,
            "UNRECOGNIZED_AGENT_STATUS",
        )

    def test_unsupported_source_agent(self):

        received = build_knowledge_result()

        received.source_agent = (
            "unsupported_agent"
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_finding(
            result,
            "UNSUPPORTED_RESULT_CONTENT",
        )


    # GROUP 2: KNOWLEDGE VALIDATION

    def test_valid_documentary_result(self):

        received = build_knowledge_result()

        result = self.validate_result(
            received,
            use_default_context=False,
        )

        self.assertEqual(
            result.status,
            "approved",
        )

        self.assertEqual(
            result.findings,
            [],
        )

    def test_missing_documentary_answer(self):

        for answer in [None, "", " "]:

            with self.subTest(answer=answer):

                received = build_knowledge_result(
                    payload_overrides={
                        "answer": answer,
                    },
                )

                result = self.validate_result(received)

                self.assertEqual(
                    result.status,
                    "insufficient_information",
                )

                self.assert_finding(
                    result,
                    "KNOWLEDGE_ANSWER_MISSING",
                    "CV05",
                )

    def test_missing_or_invalid_documentary_sources(self):

        invalid_sources = [
            None,
            [],
            [{}],
            ["invalid_source"],
        ]

        for sources in invalid_sources:

            with self.subTest(sources=sources):

                received = build_knowledge_result(
                    payload_overrides={
                        "sources": sources,
                    },
                )

                result = self.validate_result(received)

                self.assertEqual(
                    result.status,
                    "insufficient_information",
                )

                self.assert_finding(
                    result,
                    "KNOWLEDGE_SOURCES_MISSING",
                    "CV05",
                )


    # GROUP 3: VISION VALIDATION

    def test_valid_vision_identification(self):

        received = build_vision_result()

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "approved",
        )

        self.assertIsNone(
            result.rules_result,
        )

    def test_invalid_vision_content(self):

        received = build_vision_result(
            payload_overrides={
                "predictions": "invalid_predictions",
            },
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_finding(
            result,
            "INVALID_VISION_CONTENT",
        )

    def test_missing_vision_predictions(self):

        received = build_vision_result(
            payload_overrides={
                "predictions": [],
            },
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_finding(
            result,
            "VISION_PREDICTIONS_MISSING",
        )

    def test_vision_food_facts_conflict(self):

        from app.ai_module.agents.analysis_validation.models import (
            CandidateFoodFacts,
        )

        received = build_vision_result(
            food_name="Apple",
        )

        received.food_facts = CandidateFoodFacts(
            name="Banana",
            ingredients=["Banana"],
            allergens=[],
            calories_kcal=105,
            data_source="database",
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_finding(
            result,
            "VISION_FOOD_FACTS_CONFLICT",
            "CV06",
        )


    # GROUP 4: PLANNER VALIDATION

    def test_missing_candidate_content(self):

        received = build_planner_result(
            payload_overrides={
                "candidate_food": " ",
            },
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_finding(
            result,
            "CANDIDATE_CONTENT_MISSING",
        )

    def test_candidate_food_name_conflict(self):

        received = build_planner_result(
            payload_overrides={
                "candidate_food": "Rice",
            },
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_finding(
            result,
            "CANDIDATE_FOOD_NAME_CONFLICT",
            "CV06",
        )

    def test_invalid_reported_calories(self):

        invalid_values = [
            -10,
            True,
            "invalid_value",
        ]

        for value in invalid_values:

            with self.subTest(value=value):

                received = build_planner_result(
                    payload_overrides={
                        "estimated_calories_kcal": value,
                    },
                )

                result = self.validate_result(received)

                self.assertEqual(
                    result.status,
                    "insufficient_information",
                )

                self.assert_finding(
                    result,
                    "INVALID_REPORTED_CALORIES",
                )

    def test_missing_structured_calorie_value(self):

        received = build_planner_result(
            food_facts_overrides={
                "calories_kcal": None,
            },
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_finding(
            result,
            "CANDIDATE_CALORIE_FACT_MISSING",
        )

    def test_candidate_calorie_conflict(self):

        received = build_planner_result(
            calories_kcal=350,
            payload_overrides={
                "estimated_calories_kcal": 500,
            },
        )

        result = self.validate_result(received)

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_finding(
            result,
            "CANDIDATE_CALORIE_CONFLICT",
            "CV06",
        )

    def test_candidate_calorie_comparison_tolerance(self):

        test_cases = [
            (350, False),
            (350.5, False),
            (351, False),
            (351.1, True),
        ]

        for reported_calories, expected_conflict in test_cases:

            with self.subTest(
                reported_calories=reported_calories,
            ):

                received = build_planner_result(
                    calories_kcal=350,
                    payload_overrides={
                        "estimated_calories_kcal": (
                            reported_calories
                        ),
                    },
                )

                result = self.validate_result(received)

                codes = self.get_finding_codes(result)

                self.assertEqual(
                    "CANDIDATE_CALORIE_CONFLICT" in codes,
                    expected_conflict,
                )

                if expected_conflict:

                    self.assertEqual(
                        result.status,
                        "insufficient_information",
                    )

                else:

                    self.assertIn(
                        result.status,
                        {
                            "approved",
                            "approved_with_warnings",
                        },
                    )


    # GROUP 5: NUTRITIONAL CONTEXT CONSISTENCY

    def test_consistent_nutritional_context(self):

        result = self.validate_result(
            build_planner_result(),
        )

        self.assertNotIn(
            "NUTRITIONAL_CONTEXT_INCONSISTENT",
            self.get_finding_codes(result),
        )

        self.assertIn(
            result.status,
            {
                "approved",
                "approved_with_warnings",
            },
        )

    def test_inconsistent_remaining_nutrients(self):

        test_cases = [
            ("calories_kcal", 1000),
            ("protein_g", 50),
            ("fats_g", 20),
            ("carbohydrates_g", 100),
        ]

        for nutrient, remaining_value in test_cases:

            with self.subTest(nutrient=nutrient):

                result = self.validate_result(
                    build_planner_result(),
                    context_overrides={
                        "remaining_nutrients": {
                            nutrient: remaining_value,
                        },
                    },
                )

                self.assertEqual(
                    result.status,
                    "insufficient_information",
                )

                self.assert_finding(
                    result,
                    "NUTRITIONAL_CONTEXT_INCONSISTENT",
                    "CV06",
                )

                self.assertTrue(
                    any(
                        information.required
                        for information
                        in result.missing_information
                    ),
                )

    def test_consistent_context_after_exceeding_target(self):

        result = self.validate_result(
            build_planner_result(),
            context_overrides={
                "current_consumption": {
                    "calories_kcal": 2200,
                },
                "remaining_nutrients": {
                    "calories_kcal": 0,
                },
            },
        )

        self.assertNotIn(
            "NUTRITIONAL_CONTEXT_INCONSISTENT",
            self.get_finding_codes(result),
        )

        self.assertIn(
            result.status,
            {
                "approved",
                "approved_with_warnings",
            },
        )


    # GROUP 6: ERROR HANDLING AND DATA ISOLATION

    def test_individual_validation_execution_failure(self):

        request = build_validation_request([
            build_knowledge_result(),
        ])

        with patch.object(
            self.agent,
            "_validate_result",
            side_effect=RuntimeError(
                "Controlled validation failure.",
            ),
        ):

            response = self.agent.run(request)

        result = response.results[0]

        self.assertEqual(
            result.status,
            "error",
        )

        self.assert_finding(
            result,
            "INDIVIDUAL_VALIDATION_ERROR",
        )

        self.assertEqual(
            result.result_id,
            request.results[0].result_id,
        )

    def test_contradiction_handling_and_data_isolation(self):

        conflicting_result = build_planner_result(
            result_id="result_01",
            payload_overrides={
                "estimated_calories_kcal": 500,
            },
        )

        independent_result = build_knowledge_result(
            result_id="result_02",
        )

        request = build_handling_request(
            build_validation_request([
                conflicting_result,
                independent_result,
            ]),
        )

        original_request = deepcopy(
            request.model_dump(),
        )

        report = self.agent.run_with_report(
            request,
        )

        decisions = {
            decision.result_id: decision
            for decision in report.decisions
        }

        self.assertEqual(
            decisions["result_01"].usage_status,
            "excluded",
        )

        self.assertIn(
            "resolve_conflict",
            decisions["result_01"].actions,
        )

        self.assertNotIn(
            "use_result",
            decisions["result_01"].actions,
        )

        self.assertEqual(
            decisions["result_02"].usage_status,
            "usable",
        )

        self.assertTrue(
            any(
                issue.code == "CANDIDATE_CALORIE_CONFLICT"
                and issue.category == "contradiction"
                and issue.blocking
                and issue.affected_result_ids == ["result_01"]
                for issue in report.issues
            ),
        )

        self.assertEqual(
            request.model_dump(),
            original_request,
        )


if __name__ == "__main__":

    unittest.main()