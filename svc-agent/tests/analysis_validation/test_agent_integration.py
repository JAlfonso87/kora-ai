import unittest

from copy import deepcopy
from unittest.mock import patch

from app.ai_module.agents.analysis_validation.agent import (
    AnalysisValidationAgent,
)

from app.ai_module.agents.analysis_validation.models import (
    AnalysisValidationResult,
)

from app.ai_module.agents.analysis_validation.handling_models import (
    ResultHandlingReport,
)

from tests.analysis_validation.fixtures import (
    DEFAULT_SESSION_ID,
    build_nutritional_context,
    build_knowledge_result,
    build_planner_result,
    build_vision_result,
    build_validation_request,
    build_handling_request,
    build_comparison,
)


class AgentIntegrationTests(unittest.TestCase):
    """Test the complete analysis and validation workflow."""

    def setUp(self):

        self.agent = AnalysisValidationAgent(
            session_id=DEFAULT_SESSION_ID,
        )

    def generate_report(
        self,
        results,
        comparisons=None,
        context_overrides=None,
    ):

        context = build_nutritional_context(
            overrides=context_overrides,
        )

        validation_request = build_validation_request(
            results=results,
            nutritional_context=context,
        )

        request = build_handling_request(
            validation_request,
            comparisons,
        )

        original_request = deepcopy(
            request.model_dump(),
        )

        report = self.agent.run_with_report(
            request,
        )

        self.assertEqual(
            request.model_dump(),
            original_request,
        )

        self.assert_report_consistency(report)

        return report

    def get_decisions(self, report):

        return {
            decision.result_id: decision
            for decision in report.decisions
        }

    def get_validated_results(self, report):

        return {
            result.result_id: result
            for result in report.validation_result.results
        }

    def get_issue_codes(self, report):

        return {
            issue.code
            for issue in report.issues
        }

    def assert_report_consistency(self, report):

        self.assertIsInstance(
            report,
            ResultHandlingReport,
        )

        self.assertEqual(
            len(report.validation_result.results),
            len(report.decisions),
        )

        decisions = self.get_decisions(report)

        result_ids = {
            result.result_id
            for result in report.validation_result.results
        }

        self.assertEqual(
            set(decisions),
            result_ids,
        )

        for result in report.validation_result.results:

            decision = decisions[result.result_id]

            self.assertEqual(
                decision.validation_status,
                result.status,
            )

            self.assertEqual(
                len(decision.actions),
                len(set(decision.actions)),
            )

            if decision.usage_status != "usable":

                self.assertNotIn(
                    "use_result",
                    decision.actions,
                )

            if result.status in {
                "blocked",
                "insufficient_information",
                "error",
            }:

                self.assertEqual(
                    decision.usage_status,
                    "excluded",
                )

        for issue in report.issues:

            for result_id in issue.affected_result_ids:

                self.assertIn(
                    result_id,
                    decisions,
                )

                self.assertNotEqual(
                    decisions[result_id].usage_status,
                    "usable",
                )

                if issue.blocking:

                    self.assertEqual(
                        decisions[result_id].usage_status,
                        "excluded",
                    )


    # GROUP 1: PUBLIC INTERFACE COMPATIBILITY

    def test_original_run_contract(self):

        request = build_validation_request([
            build_knowledge_result(),
        ])

        response = self.agent.run(request)

        self.assertIsInstance(
            response,
            AnalysisValidationResult,
        )

        self.assertEqual(
            response.status,
            "approved",
        )

        self.assertEqual(
            response.query,
            request.query,
        )

        self.assertEqual(
            len(response.results),
            1,
        )

    def test_run_with_report_executes_validation_once(self):

        request = build_handling_request(
            build_validation_request([
                build_knowledge_result(),
            ]),
        )

        with patch.object(
            self.agent,
            "run",
            wraps=self.agent.run,
        ) as mocked_run:

            report = self.agent.run_with_report(
                request,
            )

            mocked_run.assert_called_once()

        self.assert_report_consistency(report)

        self.assertEqual(
            report.decisions[0].usage_status,
            "usable",
        )

    def test_report_preserves_original_validation_response(self):

        validation_request = build_validation_request([
            build_knowledge_result("result_01"),
            build_knowledge_result(
                "result_02",
                status="no_information",
            ),
        ])

        original_response = self.agent.run(
            validation_request,
        )

        report = self.agent.run_with_report(
            build_handling_request(
                validation_request,
            ),
        )

        self.assertEqual(
            report.validation_result,
            original_response,
        )

        self.assert_report_consistency(report)


    # GROUP 2: MIXED VALIDATION RESULTS

    def test_all_validation_statuses_in_single_request(self):

        results = [
            build_knowledge_result(
                "result_01",
            ),
            build_planner_result(
                "result_02",
                food_facts_overrides={
                    "data_source": "llm_estimate",
                },
            ),
            build_knowledge_result(
                "result_03",
                status="no_information",
            ),
            build_planner_result(
                "result_04",
                food_facts_overrides={
                    "ingredients": ["Oats", "Milk"],
                    "allergens": ["Milk"],
                },
            ),
            build_knowledge_result(
                "result_05",
                status="error",
            ),
        ]

        report = self.generate_report(results)

        validated = self.get_validated_results(
            report,
        )

        decisions = self.get_decisions(report)

        expected = {
            "result_01": (
                "approved",
                "usable",
            ),
            "result_02": (
                "approved_with_warnings",
                "review_required",
            ),
            "result_03": (
                "insufficient_information",
                "excluded",
            ),
            "result_04": (
                "blocked",
                "excluded",
            ),
            "result_05": (
                "error",
                "excluded",
            ),
        }

        for result_id, statuses in expected.items():

            with self.subTest(result_id=result_id):

                validation_status, usage_status = statuses

                self.assertEqual(
                    validated[result_id].status,
                    validation_status,
                )

                self.assertEqual(
                    decisions[result_id].usage_status,
                    usage_status,
                )

        self.assertEqual(
            report.validation_result.status,
            "approved_with_warnings",
        )

        self.assertEqual(
            [
                result.result_id
                for result in report.validation_result.results
            ],
            [
                result.result_id
                for result in results
            ],
        )

        self.assertEqual(
            [
                decision.result_id
                for decision in report.decisions
            ],
            [
                result.result_id
                for result in results
            ],
        )

    def test_request_without_usable_results(self):

        report = self.generate_report([
            build_knowledge_result(
                "result_01",
                status="error",
            ),
            build_knowledge_result(
                "result_02",
                status="no_information",
            ),
            build_planner_result(
                "result_03",
                food_facts_overrides={
                    "allergens": ["Milk"],
                },
            ),
        ])

        self.assertEqual(
            report.validation_result.status,
            "error",
        )

        self.assertTrue(
            all(
                decision.usage_status == "excluded"
                for decision in report.decisions
            ),
        )

        self.assertTrue(
            all(
                "exclude_result" in decision.actions
                for decision in report.decisions
            ),
        )


    # GROUP 3: RULES AND BAYES INTEGRATION

    def test_real_rules_and_bayesian_reasoning(self):

        received = build_planner_result(
            bayes_requests=[
                {
                    "scenario_id": "nutritional_priority",
                },
            ],
        )

        report = self.generate_report([
            received,
        ])

        result = report.validation_result.results[0]

        self.assertIsNotNone(
            result.rules_result,
        )

        self.assertTrue(
            result.rules_result.rule_results,
        )

        self.assertEqual(
            len(result.bayes_results),
            1,
        )

        bayes_result = result.bayes_results[0]

        self.assertIs(
            bayes_result["success"],
            True,
        )

        self.assertEqual(
            bayes_result["scenario_id"],
            "nutritional_priority",
        )

        self.assertIn(
            "protein_below_target",
            bayes_result["applied_evidence"],
        )

        self.assertIn(
            "CV07",
            result.evaluated_criteria,
        )

        self.assertEqual(
            result.status,
            "approved_with_warnings",
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "review_required",
        )

        self.assertIn(
            "BAYES_MODEL_LIMITATION",
            self.get_issue_codes(report),
        )

    def test_deterministic_block_prevents_bayesian_reasoning(self):

        received = build_planner_result(
            food_facts_overrides={
                "ingredients": ["Oats", "Milk"],
                "allergens": ["Milk"],
            },
            bayes_requests=[
                {
                    "scenario_id": "meal_suitability",
                    "evidence": {
                        "restrictions_ok": True,
                        "preferred_food": True,
                    },
                },
            ],
        )

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            wraps=self.agent.bayes_tool.bayes_reasoning_query,
        ) as mocked_bayes:

            report = self.generate_report([
                received,
            ])

            mocked_bayes.assert_not_called()

        result = report.validation_result.results[0]

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertEqual(
            result.bayes_results,
            [],
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "excluded",
        )

        self.assertIn(
            "find_alternative",
            report.decisions[0].actions,
        )

        self.assertIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_issue_codes(report),
        )

    def test_missing_information_prevents_bayesian_reasoning(self):

        received = build_planner_result(
            food_facts_overrides={
                "ingredients": None,
                "allergens": None,
            },
            bayes_requests=[
                {
                    "scenario_id": "meal_suitability",
                },
            ],
        )

        with patch.object(
            self.agent.bayes_tool,
            "bayes_reasoning_query",
            wraps=self.agent.bayes_tool.bayes_reasoning_query,
        ) as mocked_bayes:

            report = self.generate_report([
                received,
            ])

            mocked_bayes.assert_not_called()

        result = report.validation_result.results[0]

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assertEqual(
            result.bayes_results,
            [],
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "excluded",
        )

        self.assertIn(
            "request_information",
            report.decisions[0].actions,
        )

        self.assertTrue(
            any(
                issue.category == "insufficient_information"
                and issue.blocking
                for issue in report.issues
            ),
        )


    # GROUP 4: CROSS-RESULT HANDLING

    def test_cross_result_calorie_conflict_preserves_validation(self):

        report = self.generate_report(
            results=[
                build_planner_result(
                    "result_01",
                    calories_kcal=350,
                ),
                build_planner_result(
                    "result_02",
                    calories_kcal=500,
                ),
                build_knowledge_result(
                    "result_03",
                ),
            ],
            comparisons=[
                build_comparison(),
            ],
        )

        validated = self.get_validated_results(
            report,
        )

        decisions = self.get_decisions(report)

        for result_id in [
            "result_01",
            "result_02",
        ]:

            self.assertIn(
                validated[result_id].status,
                {
                    "approved",
                    "approved_with_warnings",
                },
            )

            self.assertEqual(
                decisions[result_id].usage_status,
                "excluded",
            )

            self.assertIn(
                "resolve_conflict",
                decisions[result_id].actions,
            )

        self.assertEqual(
            decisions["result_03"].usage_status,
            "usable",
        )

        self.assertTrue(
            any(
                issue.code == "CROSS_RESULT_CALORIE_CONFLICT"
                and issue.blocking
                and issue.affected_result_ids == [
                    "result_01",
                    "result_02",
                ]
                for issue in report.issues
            ),
        )

    def test_independent_food_alternatives_remain_independent(self):

        report = self.generate_report([
            build_planner_result(
                "result_01",
                calories_kcal=350,
            ),
            build_planner_result(
                "result_02",
                calories_kcal=500,
            ),
        ])

        self.assertNotIn(
            "CROSS_RESULT_CALORIE_CONFLICT",
            self.get_issue_codes(report),
        )

        self.assertTrue(
            all(
                decision.usage_status in {
                    "usable",
                    "review_required",
                }
                for decision in report.decisions
            ),
        )

    def test_shared_candidate_restriction(self):

        report = self.generate_report(
            results=[
                build_planner_result(
                    "result_01",
                ),
                build_planner_result(
                    "result_02",
                    food_facts_overrides={
                        "ingredients": ["Oats", "Milk"],
                        "allergens": ["Milk"],
                    },
                ),
                build_knowledge_result(
                    "result_03",
                ),
            ],
            comparisons=[
                build_comparison(
                    comparison_type="same_candidate_restrictions",
                    scope_id="candidate_001",
                ),
            ],
        )

        validated = self.get_validated_results(
            report,
        )

        decisions = self.get_decisions(report)

        self.assertIn(
            validated["result_01"].status,
            {
                "approved",
                "approved_with_warnings",
            },
        )

        self.assertEqual(
            validated["result_02"].status,
            "blocked",
        )

        for result_id in [
            "result_01",
            "result_02",
        ]:

            self.assertEqual(
                decisions[result_id].usage_status,
                "excluded",
            )

            self.assertIn(
                "find_alternative",
                decisions[result_id].actions,
            )

        self.assertIn(
            "CROSS_RESULT_BLOCKING_RESTRICTION",
            self.get_issue_codes(report),
        )

        self.assertEqual(
            decisions["result_03"].usage_status,
            "usable",
        )

    def test_cross_result_vision_conflict(self):

        report = self.generate_report(
            results=[
                build_vision_result(
                    "result_01",
                    food_name="Apple",
                ),
                build_vision_result(
                    "result_02",
                    food_name="Banana",
                ),
            ],
            comparisons=[
                build_comparison(
                    comparison_type="same_image_identification",
                    scope_id="image_001",
                ),
            ],
        )

        self.assertEqual(
            report.validation_result.status,
            "approved",
        )

        self.assertTrue(
            all(
                decision.usage_status == "excluded"
                for decision in report.decisions
            ),
        )

        self.assertTrue(
            all(
                "resolve_conflict" in decision.actions
                for decision in report.decisions
            ),
        )

        self.assertIn(
            "CROSS_RESULT_VISION_CONFLICT",
            self.get_issue_codes(report),
        )


    # GROUP 5: FAILURE ISOLATION

    def test_individual_failure_does_not_interrupt_other_results(self):

        original_validate = self.agent._validate_result

        call_count = 0

        def validate_with_controlled_failure(
            *args,
            **kwargs,
        ):

            nonlocal call_count

            call_count += 1

            if call_count == 1:

                raise RuntimeError(
                    "Controlled individual validation failure.",
                )

            return original_validate(
                *args,
                **kwargs,
            )

        with patch.object(
            self.agent,
            "_validate_result",
            side_effect=validate_with_controlled_failure,
        ) as mocked_validate:

            report = self.generate_report([
                build_knowledge_result("result_01"),
                build_knowledge_result("result_02"),
                build_knowledge_result("result_03"),
            ])

            self.assertEqual(
                mocked_validate.call_count,
                3,
            )

        validated = self.get_validated_results(
            report,
        )

        decisions = self.get_decisions(report)

        self.assertEqual(
            validated["result_01"].status,
            "error",
        )

        self.assertEqual(
            decisions["result_01"].usage_status,
            "excluded",
        )

        self.assertIn(
            "retry_evaluation",
            decisions["result_01"].actions,
        )

        for result_id in [
            "result_02",
            "result_03",
        ]:

            self.assertEqual(
                validated[result_id].status,
                "approved",
            )

            self.assertEqual(
                decisions[result_id].usage_status,
                "usable",
            )

        self.assertEqual(
            report.validation_result.status,
            "approved_with_warnings",
        )


    # GROUP 6: REGRESSION AND STATE ISOLATION

    def test_nutritional_context_does_not_leak_between_requests(self):

        blocked_report = self.generate_report(
            results=[
                build_planner_result(),
            ],
            context_overrides={
                "food_restrictions": {
                    "avoided_foods": ["Oatmeal"],
                },
            },
        )

        valid_report = self.generate_report([
            build_planner_result(),
        ])

        self.assertEqual(
            blocked_report.decisions[0].usage_status,
            "excluded",
        )

        self.assertIn(
            valid_report.decisions[0].usage_status,
            {
                "usable",
                "review_required",
            },
        )

        self.assertNotIn(
            "DIRECT_AVOIDED_FOOD_MATCH",
            self.get_issue_codes(valid_report),
        )

        self.assertNotIn(
            "USER_AVOIDED_FOOD",
            self.get_issue_codes(valid_report),
        )

    def test_repeated_execution_preserves_behavior(self):

        request = build_handling_request(
            build_validation_request([
                build_knowledge_result("result_01"),
                build_vision_result("result_02"),
                build_knowledge_result(
                    "result_03",
                    status="no_information",
                ),
            ]),
        )

        first_report = self.agent.run_with_report(
            request,
        )

        second_report = self.agent.run_with_report(
            request,
        )

        self.assertEqual(
            first_report,
            second_report,
        )

        self.assertIsNot(
            first_report,
            second_report,
        )

        self.assertIsNot(
            first_report.validation_result,
            second_report.validation_result,
        )

        self.assert_report_consistency(
            first_report,
        )

        self.assert_report_consistency(
            second_report,
        )


    # GROUP 7: REPORT SERIALIZATION AND DATA ISOLATION

    def test_complete_report_serialization_and_data_isolation(self):

        request = build_handling_request(
            build_validation_request([
                build_knowledge_result(
                    "result_01",
                ),
                build_planner_result(
                    "result_02",
                    food_facts_overrides={
                        "allergens": ["Milk"],
                    },
                ),
                build_planner_result(
                    "result_03",
                    bayes_requests=[
                        {
                            "scenario_id": "nutritional_priority",
                        },
                    ],
                ),
            ]),
        )

        original_request = deepcopy(
            request.model_dump(),
        )

        report = self.agent.run_with_report(
            request,
        )

        self.assert_report_consistency(report)

        decisions = self.get_decisions(report)

        self.assertEqual(
            decisions["result_01"].usage_status,
            "usable",
        )

        self.assertEqual(
            decisions["result_02"].usage_status,
            "excluded",
        )

        self.assertEqual(
            decisions["result_03"].usage_status,
            "review_required",
        )

        serialized = report.model_dump_json()

        restored = (
            ResultHandlingReport.model_validate_json(
                serialized,
            )
        )

        self.assertEqual(
            restored,
            report,
        )

        original_report = deepcopy(
            report.model_dump(),
        )

        restored.validation_result.results[0].summary = (
            "Modified report summary."
        )

        restored.issues[0].metadata[
            "controlled_change"
        ] = True

        self.assertEqual(
            report.model_dump(),
            original_report,
        )

        self.assertEqual(
            request.model_dump(),
            original_request,
        )


if __name__ == "__main__":

    unittest.main()