import unittest

from copy import deepcopy
from math import isfinite
from unittest.mock import patch

from app.ai_module.agents.analysis_validation.agent import (
    AnalysisValidationAgent,
)

from app.ai_module.agents.analysis_validation.models import (
    ReceivedAgentResult,
)

from app.ai_module.agents.analysis_validation.handling_models import (
    ResultHandlingReport,
)

from tests.analysis_validation.fixtures import (
    DEFAULT_SESSION_ID,
    build_planner_result,
    build_knowledge_result,
    build_validation_request,
    build_handling_request,
)


class BayesianValidationTests(unittest.TestCase):
    """Test Bayesian reasoning within the validation workflow."""

    def setUp(self):

        self.agent = AnalysisValidationAgent(
            session_id=DEFAULT_SESSION_ID,
        )

    def build_bayesian_result(
        self,
        scenario_id,
        evidence=None,
        food_facts_overrides=None,
    ):

        bayes_request = {
            "scenario_id": scenario_id,
        }

        if evidence is not None:

            bayes_request["evidence"] = evidence

        return build_planner_result(
            food_facts_overrides=food_facts_overrides,
            bayes_requests=[bayes_request],
        )

    def validate_result(self, received_result):

        request = build_validation_request([
            received_result,
        ])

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

    def assert_valid_bayesian_output(
        self,
        bayes_result,
        scenario_id,
        allowed_decisions,
    ):

        self.assertIs(
            bayes_result.get("success"),
            True,
        )

        self.assertEqual(
            bayes_result.get("scenario_id"),
            scenario_id,
        )

        self.assertIs(
            bayes_result.get("safety_block"),
            False,
        )

        self.assertIn(
            bayes_result.get("decision"),
            allowed_decisions,
        )

        self.assertIn(
            bayes_result.get("confidence_level"),
            {"low", "medium", "high"},
        )

        self.assertIsInstance(
            bayes_result.get("ambiguous"),
            bool,
        )

        self.assertTrue(
            bayes_result.get("applied_evidence"),
        )

        posteriors = bayes_result.get(
            "posteriors",
            [],
        )

        self.assertTrue(posteriors)

        probabilities = [
            posterior["probability"]
            for posterior in posteriors
        ]

        for probability in probabilities:

            self.assertTrue(
                isfinite(probability),
            )

            self.assertGreaterEqual(
                probability,
                0.0,
            )

            self.assertLessEqual(
                probability,
                1.0,
            )

        self.assertAlmostEqual(
            sum(probabilities),
            1.0,
            delta=len(probabilities) * 0.00005 + 1e-9,
        )

        hypothesis_ids = [
            posterior["id"]
            for posterior in posteriors
        ]

        self.assertEqual(
            len(hypothesis_ids),
            len(set(hypothesis_ids)),
        )

        most_probable = bayes_result[
            "most_probable"
        ]

        self.assertIn(
            most_probable["hypothesis_id"],
            hypothesis_ids,
        )

        self.assertAlmostEqual(
            most_probable["probability"],
            max(probabilities),
            delta=0.0001,
        )


    # GROUP 1: REAL BAYESIAN SCENARIOS

    def test_meal_suitability_scenario(self):

        received = self.build_bayesian_result(
            scenario_id="meal_suitability",
        )

        result = self.validate_result(received)

        self.assertEqual(
            len(result.bayes_results),
            1,
        )

        self.assert_valid_bayesian_output(
            result.bayes_results[0],
            "meal_suitability",
            {
                "recommend",
                "recommend_with_caution",
                "do_not_recommend",
            },
        )

        self.assertIn(
            "CV07",
            result.evaluated_criteria,
        )

        self.assertIn(
            "BAYES_MODEL_LIMITATION",
            self.get_finding_codes(result),
        )

        self.assertEqual(
            result.status,
            "approved_with_warnings",
        )

    def test_nutritional_priority_scenario(self):

        received = self.build_bayesian_result(
            scenario_id="nutritional_priority",
        )

        result = self.validate_result(received)

        self.assertEqual(
            len(result.bayes_results),
            1,
        )

        self.assert_valid_bayesian_output(
            result.bayes_results[0],
            "nutritional_priority",
            {
                "prioritize_protein",
                "prioritize_calories",
                "maintain_balance",
                "request_more_context",
            },
        )

        self.assertIn(
            "protein_below_target",
            result.bayes_results[0]["applied_evidence"],
        )

        self.assertIn(
            "calories_below_target",
            result.bayes_results[0]["applied_evidence"],
        )

        self.assertIn(
            "BAYES_MODEL_LIMITATION",
            self.get_finding_codes(result),
        )

    def test_recommendation_confidence_scenario(self):

        received = self.build_bayesian_result(
            scenario_id="recommendation_confidence",
            food_facts_overrides={
                "calories_kcal": None,
            },
        )

        received.payload.pop(
            "estimated_calories_kcal",
            None,
        )

        result = self.validate_result(received)

        self.assertEqual(
            len(result.bayes_results),
            1,
        )

        self.assert_valid_bayesian_output(
            result.bayes_results[0],
            "recommendation_confidence",
            {
                "accept_recommendation",
                "accept_with_review",
                "request_more_context",
            },
        )

        self.assertIn(
            "¬nutrition_data_available",
            result.bayes_results[0]["applied_evidence"],
        )

        self.assertIn(
            "BAYES_MODEL_LIMITATION",
            self.get_finding_codes(result),
        )

    def test_multiple_bayesian_scenarios(self):

        received = build_planner_result(
            food_facts_overrides={
                "calories_kcal": None,
            },
            bayes_requests=[
                {
                    "scenario_id": "meal_suitability",
                },
                {
                    "scenario_id": "nutritional_priority",
                },
                {
                    "scenario_id": "recommendation_confidence",
                },
            ],
        )

        received.payload.pop(
            "estimated_calories_kcal",
            None,
        )

        result = self.validate_result(received)

        self.assertEqual(
            len(result.bayes_results),
            3,
        )

        self.assertEqual(
            [
                item["scenario_id"]
                for item in result.bayes_results
            ],
            [
                "meal_suitability",
                "nutritional_priority",
                "recommendation_confidence",
            ],
        )

        self.assertTrue(
            all(
                item.get("success") is True
                for item in result.bayes_results
            ),
        )

        self.assertEqual(
            result.status,
            "approved_with_warnings",
        )


    # GROUP 2: EVIDENCE VALIDATION

    def test_conflicting_proposed_evidence(self):

        received = self.build_bayesian_result(
            scenario_id="nutritional_priority",
            evidence={
                "protein_below_target": False,
            },
        )

        result = self.validate_result(received)

        self.assertIn(
            "BAYES_EVIDENCE_CONFLICT",
            self.get_finding_codes(result),
        )

        self.assertTrue(result.bayes_results)

        applied_evidence = result.bayes_results[0][
            "applied_evidence"
        ]

        self.assertIn(
            "protein_below_target",
            applied_evidence,
        )

        self.assertNotIn(
            "¬protein_below_target",
            applied_evidence,
        )

    def test_unverified_proposed_evidence(self):

        received = self.build_bayesian_result(
            scenario_id="meal_suitability",
            evidence={
                "macros_ok": True,
            },
        )

        result = self.validate_result(received)

        self.assertIn(
            "BAYES_EVIDENCE_UNVERIFIED",
            self.get_finding_codes(result),
        )

        self.assertTrue(result.bayes_results)

        applied_evidence = result.bayes_results[0][
            "applied_evidence"
        ]

        self.assertNotIn(
            "macros_ok",
            applied_evidence,
        )

        self.assertNotIn(
            "¬macros_ok",
            applied_evidence,
        )

    def test_evidence_not_applicable_to_scenario(self):

        received = self.build_bayesian_result(
            scenario_id="nutritional_priority",
            evidence={
                "macros_ok": True,
            },
        )

        result = self.validate_result(received)

        self.assertIn(
            "BAYES_EVIDENCE_NOT_APPLICABLE",
            self.get_finding_codes(result),
        )

        self.assertTrue(result.bayes_results)

        self.assertNotIn(
            "macros_ok",
            result.bayes_results[0]["applied_evidence"],
        )

    def test_insufficient_bayesian_evidence(self):

        data = build_knowledge_result().model_dump()

        data["bayes_requests"] = [
            {
                "scenario_id": "recommendation_confidence",
            },
        ]

        received = ReceivedAgentResult.model_validate(
            data,
        )

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            wraps=self.agent.bayes_tool.bayes_reasoning_query,
        ) as mocked_bayes:

            result = self.validate_result(received)

            mocked_bayes.assert_not_called()

        self.assertEqual(
            result.bayes_results,
            [],
        )

        self.assertIn(
            "BAYES_EVIDENCE_INSUFFICIENT",
            self.get_finding_codes(result),
        )

        self.assertEqual(
            result.status,
            "approved_with_warnings",
        )


    # GROUP 3: SAFETY AND EVALUATION PRECONDITIONS

    def test_registered_allergy_prevents_bayesian_execution(self):

        received = self.build_bayesian_result(
            scenario_id="meal_suitability",
            evidence={
                "restrictions_ok": True,
                "macros_ok": True,
            },
            food_facts_overrides={
                "ingredients": ["Oats", "Milk"],
                "allergens": ["Milk"],
            },
        )

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            wraps=self.agent.bayes_tool.bayes_reasoning_query,
        ) as mocked_bayes:

            result = self.validate_result(received)

            mocked_bayes.assert_not_called()

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertEqual(
            result.bayes_results,
            [],
        )

        self.assertIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_finding_codes(result),
        )

    def test_missing_safety_information_prevents_bayes(self):

        received = self.build_bayesian_result(
            scenario_id="meal_suitability",
            food_facts_overrides={
                "ingredients": None,
                "allergens": None,
            },
        )

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            wraps=self.agent.bayes_tool.bayes_reasoning_query,
        ) as mocked_bayes:

            result = self.validate_result(received)

            mocked_bayes.assert_not_called()

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assertEqual(
            result.bayes_results,
            [],
        )

        self.assertTrue(
            any(
                information.required
                for information in result.missing_information
            ),
        )

    def test_agent_execution_error_prevents_bayes(self):

        data = build_knowledge_result(
            status="error",
        ).model_dump()

        data["bayes_requests"] = [
            {
                "scenario_id": "nutritional_priority",
            },
        ]

        received = ReceivedAgentResult.model_validate(
            data,
        )

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            wraps=self.agent.bayes_tool.bayes_reasoning_query,
        ) as mocked_bayes:

            result = self.validate_result(received)

            mocked_bayes.assert_not_called()

        self.assertEqual(
            result.status,
            "error",
        )

        self.assertEqual(
            result.bayes_results,
            [],
        )

        self.assertIn(
            "AGENT_EXECUTION_ERROR",
            self.get_finding_codes(result),
        )


    # GROUP 4: BAYESIAN EXECUTION ERRORS

    def test_bayesian_execution_failure(self):

        received = self.build_bayesian_result(
            scenario_id="nutritional_priority",
        )

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            side_effect=RuntimeError(
                "Controlled Bayesian execution failure.",
            ),
        ) as mocked_bayes:

            result = self.validate_result(received)

            mocked_bayes.assert_called_once()

        self.assertIn(
            "BAYES_EXECUTION_ERROR",
            self.get_finding_codes(result),
        )

        self.assertEqual(
            result.status,
            "approved_with_warnings",
        )

    def test_invalid_bayesian_output(self):

        received = self.build_bayesian_result(
            scenario_id="nutritional_priority",
        )

        invalid_response = {
            "content": {
                "success": True,
                "scenario_id": "nutritional_priority",
                "safety_block": False,
            },
            "context": None,
        }

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            return_value=invalid_response,
        ):

            result = self.validate_result(received)

        codes = self.get_finding_codes(result)

        self.assertTrue(
            codes.intersection({
                "BAYES_EXECUTION_ERROR",
                "BAYES_RESULT_INVALID",
            }),
        )

        self.assertNotIn(
            "BAYES_SUGGESTED_DECISION",
            codes,
        )

        self.assertNotIn(
            "BAYES_HIGH_CONFIDENCE",
            codes,
        )

        self.assertNotEqual(
            result.status,
            "approved",
        )

    def test_applied_evidence_mismatch(self):

        received = self.build_bayesian_result(
            scenario_id="nutritional_priority",
        )

        original_bayes_method = (
            self.agent.bayes_tool.bayes_reasoning_query
        )

        def inconsistent_bayesian_response(*args, **kwargs):

            response = deepcopy(
                original_bayes_method(
                    *args,
                    **kwargs,
                ),
            )

            response["content"]["applied_evidence"] = [
                "unsupported_evidence",
            ]

            return response

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            side_effect=inconsistent_bayesian_response,
        ):

            result = self.validate_result(received)

        codes = self.get_finding_codes(result)

        self.assertIn(
            "BAYES_EXECUTION_ERROR",
            codes,
        )

        self.assertNotIn(
            "BAYES_SUGGESTED_DECISION",
            codes,
        )

        self.assertNotIn(
            "BAYES_HIGH_CONFIDENCE",
            codes,
        )

        self.assertNotEqual(
            result.status,
            "approved",
        )


    # GROUP 5: SAFETY BLOCK PROPAGATION

    def test_bayesian_safety_block_is_preserved(self):

        received = self.build_bayesian_result(
            scenario_id="meal_suitability",
        )

        blocked_response = {
            "content": {
                "success": True,
                "type": "bayes",
                "scenario_id": "meal_suitability",
                "decision": "blocked_by_safety",
                "safety_block": True,
                "safety_reason": (
                    "Controlled Bayesian safety restriction."
                ),
                "explanation": (
                    "The candidate must not be recommended."
                ),
            },
            "context": None,
        }

        request = build_handling_request(
            build_validation_request([received]),
        )

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            return_value=blocked_response,
        ):

            report = self.agent.run_with_report(
                request,
            )

        validated_result = (
            report.validation_result.results[0]
        )

        decision = report.decisions[0]

        self.assertEqual(
            validated_result.status,
            "blocked",
        )

        self.assertEqual(
            decision.usage_status,
            "excluded",
        )

        self.assertIn(
            "exclude_result",
            decision.actions,
        )

        self.assertNotIn(
            "use_result",
            decision.actions,
        )

        self.assertTrue(
            any(
                issue.code == "BAYES_SAFETY_BLOCK"
                and issue.blocking
                for issue in report.issues
            ),
        )


    # GROUP 6: REPORT INTEGRATION AND DATA ISOLATION

    def test_bayesian_report_and_data_isolation(self):

        received = self.build_bayesian_result(
            scenario_id="nutritional_priority",
        )

        request = build_handling_request(
            build_validation_request([received]),
        )

        original_request = deepcopy(
            request.model_dump(),
        )

        report = self.agent.run_with_report(
            request,
        )

        self.assertIsInstance(
            report,
            ResultHandlingReport,
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "review_required",
        )

        self.assertIn(
            "review_result",
            report.decisions[0].actions,
        )

        self.assertNotIn(
            "use_result",
            report.decisions[0].actions,
        )

        self.assertTrue(
            any(
                issue.code == "BAYES_MODEL_LIMITATION"
                and issue.source == "bayes"
                for issue in report.issues
            ),
        )

        self.assertEqual(
            request.model_dump(),
            original_request,
        )

        restored = (
            ResultHandlingReport.model_validate_json(
                report.model_dump_json(),
            )
        )

        self.assertEqual(
            restored,
            report,
        )


if __name__ == "__main__":

    unittest.main()