import unittest

from copy import deepcopy
from unittest.mock import patch

from app.ai_module.agents.analysis_validation.agent import (
    AnalysisValidationAgent,
)

from app.ai_module.agents.analysis_validation.models import (
    ValidatedAgentResult,
)

from app.ai_module.agents.analysis_validation.handling_models import (
    ResultHandlingReport,
)

from tests.analysis_validation.fixtures import (
    DEFAULT_SESSION_ID,
    build_nutritional_context,
    build_planner_result,
    build_knowledge_result,
    build_validation_request,
    build_handling_request,
)


class RuleValidationTests(unittest.TestCase):
    """Test deterministic nutritional validation and restrictions."""

    def setUp(self):

        self.agent = AnalysisValidationAgent(
            session_id=DEFAULT_SESSION_ID,
        )

    def validate_result(
        self,
        result=None,
        context_overrides=None,
        use_default_context=True,
    ):

        if result is None:

            result = build_planner_result()

        context = (
            build_nutritional_context(
                overrides=context_overrides,
            )
            if use_default_context
            else None
        )

        request = build_validation_request(
            results=[result],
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

    def get_restriction_codes(
        self,
        result,
        blocking_only=False,
    ):

        return {
            restriction.code
            for restriction in result.restrictions
            if not blocking_only or restriction.blocking
        }

    def assert_required_information(
        self,
        result,
        fact,
    ):

        self.assertTrue(
            any(
                information.fact == fact
                and information.required
                for information
                in result.missing_information
            ),
            msg=f"Required information not found: {fact}",
        )


    # GROUP 1: VALID FOOD RESULTS

    def test_valid_food_result(self):

        result = self.validate_result()

        self.assertIsInstance(
            result,
            ValidatedAgentResult,
        )

        self.assertIn(
            result.status,
            {
                "approved",
                "approved_with_warnings",
            },
        )

        self.assertIsNotNone(
            result.rules_result,
        )

        self.assertFalse(
            any(
                restriction.blocking
                for restriction in result.restrictions
            ),
        )

    def test_rules_are_executed_for_food_candidates(self):

        result = self.validate_result()

        self.assertIsNotNone(
            result.rules_result,
        )

        self.assertTrue(
            result.rules_result.rule_results,
        )

        self.assertIn(
            "CV02",
            result.evaluated_criteria,
        )

    def test_rules_not_required_for_documentary_results(self):

        result = self.validate_result(
            result=build_knowledge_result(),
        )

        self.assertEqual(
            result.status,
            "approved",
        )

        self.assertIsNone(
            result.rules_result,
        )


    # GROUP 2: ALLERGY RESTRICTIONS

    def test_registered_allergen_blocks_result(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "ingredients": [
                        "Oats",
                        "Milk",
                    ],
                    "allergens": ["Milk"],
                },
            ),
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "POSSIBLE_ALLERGEN_CONFLICT",
            self.get_finding_codes(result),
        )

        self.assertIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_finding_codes(result),
        )

    def test_allergen_conflict_is_critical(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "allergens": ["Milk"],
                },
            ),
        )

        self.assertTrue(
            any(
                finding.code == "DIRECT_ALLERGEN_CONFLICT"
                and finding.severity == "critical"
                for finding in result.findings
            ),
        )

        self.assertIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_restriction_codes(
                result,
                blocking_only=True,
            ),
        )

    def test_normalized_allergen_name(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "allergens": [" MILK "],
                },
            ),
            context_overrides={
                "food_restrictions": {
                    "allergies": ["milk"],
                },
            },
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_finding_codes(result),
        )

    def test_allergen_detected_in_ingredients(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "ingredients": [
                        "Oats",
                        "Milk",
                    ],
                    "allergens": [],
                },
            ),
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_finding_codes(result),
        )

    def test_allergen_detected_in_food_name(self):

        result = self.validate_result(
            result=build_planner_result(
                food_name="Milk",
                food_facts_overrides={
                    "ingredients": ["Milk"],
                    "allergens": [],
                },
            ),
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_finding_codes(result),
        )

    def test_unrelated_allergen_does_not_block_result(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "allergens": ["Soy"],
                },
            ),
        )

        self.assertNotEqual(
            result.status,
            "blocked",
        )

        self.assertNotIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_finding_codes(result),
        )

    def test_no_registered_allergies(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "ingredients": [
                        "Oats",
                        "Milk",
                    ],
                    "allergens": ["Milk"],
                },
            ),
            context_overrides={
                "food_restrictions": {
                    "allergies": [],
                },
            },
        )

        self.assertIn(
            result.status,
            {
                "approved",
                "approved_with_warnings",
            },
        )

        self.assertNotIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_finding_codes(result),
        )


    # GROUP 3: FOOD RESTRICTIONS

    def test_avoided_food_blocks_result(self):

        result = self.validate_result(
            context_overrides={
                "food_restrictions": {
                    "avoided_foods": ["Oatmeal"],
                },
            },
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "USER_AVOIDED_FOOD",
            self.get_finding_codes(result),
        )

        self.assertIn(
            "DIRECT_AVOIDED_FOOD_MATCH",
            self.get_restriction_codes(
                result,
                blocking_only=True,
            ),
        )

    def test_unavailable_food_blocks_result(self):

        result = self.validate_result(
            context_overrides={
                "food_restrictions": {
                    "unavailable_foods": ["Oatmeal"],
                },
            },
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "FOOD_UNAVAILABLE",
            self.get_finding_codes(result),
        )

        self.assertIn(
            "DIRECT_UNAVAILABLE_FOOD_MATCH",
            self.get_restriction_codes(
                result,
                blocking_only=True,
            ),
        )

    def test_normalized_avoided_food(self):

        result = self.validate_result(
            context_overrides={
                "food_restrictions": {
                    "avoided_foods": [" OATMEAL "],
                },
            },
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "DIRECT_AVOIDED_FOOD_MATCH",
            self.get_finding_codes(result),
        )

    def test_normalized_unavailable_food(self):

        result = self.validate_result(
            context_overrides={
                "food_restrictions": {
                    "unavailable_foods": ["oatmeal"],
                },
            },
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "DIRECT_UNAVAILABLE_FOOD_MATCH",
            self.get_finding_codes(result),
        )

    def test_unrelated_food_restrictions(self):

        result = self.validate_result(
            context_overrides={
                "food_restrictions": {
                    "avoided_foods": ["Rice"],
                    "unavailable_foods": ["Apple"],
                },
            },
        )

        self.assertIn(
            result.status,
            {
                "approved",
                "approved_with_warnings",
            },
        )

        self.assertFalse(
            self.get_restriction_codes(
                result,
                blocking_only=True,
            ),
        )

    def test_multiple_food_restrictions_preserved(self):

        result = self.validate_result(
            context_overrides={
                "food_restrictions": {
                    "avoided_foods": ["Oatmeal"],
                    "unavailable_foods": ["Oatmeal"],
                },
            },
        )

        codes = self.get_restriction_codes(
            result,
            blocking_only=True,
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "DIRECT_AVOIDED_FOOD_MATCH",
            codes,
        )

        self.assertIn(
            "DIRECT_UNAVAILABLE_FOOD_MATCH",
            codes,
        )


    # GROUP 4: REQUIRED SAFETY INFORMATION

    def test_missing_ingredients_with_registered_allergy(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "ingredients": None,
                },
            ),
        )

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assertIn(
            "FOOD_INGREDIENTS_UNVERIFIED",
            self.get_finding_codes(result),
        )

        self.assert_required_information(
            result,
            "food.ingredients",
        )

    def test_empty_ingredients_with_registered_allergy(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "ingredients": [],
                },
            ),
        )

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assert_required_information(
            result,
            "food.ingredients",
        )

    def test_missing_allergens_with_registered_allergy(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "allergens": None,
                },
            ),
        )

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assertIn(
            "FOOD_ALLERGENS_UNKNOWN",
            self.get_finding_codes(result),
        )

        self.assert_required_information(
            result,
            "food.allergens",
        )

    def test_missing_food_restrictions(self):

        result = self.validate_result(
            context_overrides={
                "food_restrictions": None,
            },
        )

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assertIn(
            "FOOD_RESTRICTIONS_UNKNOWN",
            self.get_finding_codes(result),
        )

        self.assert_required_information(
            result,
            "food_restrictions",
        )

    def test_missing_nutritional_context(self):

        result = self.validate_result(
            use_default_context=False,
        )

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assertIn(
            "FOOD_RESTRICTIONS_UNKNOWN",
            self.get_finding_codes(result),
        )

    def test_missing_structured_food_facts(self):

        result = self.validate_result(
            result=build_planner_result(
                include_food_facts=False,
            ),
        )

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assertIn(
            "CANDIDATE_FOOD_FACTS_MISSING",
            self.get_finding_codes(result),
        )

    def test_missing_food_identity(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "name": None,
                },
            ),
        )

        self.assertEqual(
            result.status,
            "insufficient_information",
        )

        self.assertIn(
            "CANDIDATE_FOOD_NAME_MISSING",
            self.get_finding_codes(result),
        )


    # GROUP 5: FOOD PREFERENCES

    def test_preferred_food_match(self):

        result = self.validate_result()

        self.assertIn(
            "PREFERRED_FOOD_MATCH",
            self.get_finding_codes(result),
        )

    def test_unrelated_food_preferences(self):

        result = self.validate_result(
            context_overrides={
                "food_preferences": {
                    "preferred_foods": ["Rice"],
                },
            },
        )

        self.assertNotIn(
            "PREFERRED_FOOD_MATCH",
            self.get_finding_codes(result),
        )

    def test_preference_does_not_override_allergy(self):

        result = self.validate_result(
            result=build_planner_result(
                food_facts_overrides={
                    "ingredients": ["Oats", "Milk"],
                    "allergens": ["Milk"],
                },
            ),
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        codes = self.get_finding_codes(result)

        self.assertIn(
            "PREFERRED_FOOD_MATCH",
            codes,
        )

        self.assertIn(
            "DIRECT_ALLERGEN_CONFLICT",
            codes,
        )

    def test_preference_does_not_override_avoided_food(self):

        result = self.validate_result(
            context_overrides={
                "food_preferences": {
                    "preferred_foods": ["Oatmeal"],
                },
                "food_restrictions": {
                    "avoided_foods": ["Oatmeal"],
                },
            },
        )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "DIRECT_AVOIDED_FOOD_MATCH",
            self.get_finding_codes(result),
        )


    # GROUP 6: NUTRITIONAL GOALS

    def test_calorie_target_reached(self):

        result = self.validate_result(
            context_overrides={
                "current_consumption": {
                    "calories_kcal": 2000,
                },
                "remaining_nutrients": {
                    "calories_kcal": 0,
                },
            },
        )

        self.assertIn(
            "CALORIE_TARGET_REACHED",
            self.get_finding_codes(result),
        )

    def test_calorie_target_exceeded(self):

        result = self.validate_result(
            context_overrides={
                "current_consumption": {
                    "calories_kcal": 2200,
                },
                "remaining_nutrients": {
                    "calories_kcal": 0,
                },
            },
        )

        self.assertIn(
            "CALORIE_TARGET_REACHED",
            self.get_finding_codes(result),
        )

    def test_protein_target_reached(self):

        result = self.validate_result(
            context_overrides={
                "current_consumption": {
                    "protein_g": 120,
                },
                "remaining_nutrients": {
                    "protein_g": 0,
                },
            },
        )

        self.assertIn(
            "PROTEIN_TARGET_REACHED",
            self.get_finding_codes(result),
        )

    def test_nutritional_targets_not_reached(self):

        result = self.validate_result()

        codes = self.get_finding_codes(result)

        self.assertNotIn(
            "CALORIE_TARGET_REACHED",
            codes,
        )

        self.assertNotIn(
            "PROTEIN_TARGET_REACHED",
            codes,
        )

    def test_calorie_target_does_not_imply_safety_block(self):

        result = self.validate_result(
            context_overrides={
                "current_consumption": {
                    "calories_kcal": 2000,
                },
                "remaining_nutrients": {
                    "calories_kcal": 0,
                },
            },
        )

        self.assertIn(
            "CALORIE_TARGET_REACHED",
            self.get_finding_codes(result),
        )

        self.assertFalse(
            self.get_restriction_codes(
                result,
                blocking_only=True,
            ),
        )


    # GROUP 7: COMPLEMENTARY NUTRITIONAL INFORMATION

    def test_missing_calorie_target(self):

        result = self.validate_result(
            context_overrides={
                "goals": {
                    "calorie_target_kcal": None,
                },
            },
        )

        self.assertIn(
            "CALORIE_TARGET_MISSING",
            self.get_finding_codes(result),
        )

    def test_missing_calorie_consumption(self):

        result = self.validate_result(
            context_overrides={
                "current_consumption": {
                    "calories_kcal": None,
                },
            },
        )

        self.assertIn(
            "CALORIE_INTAKE_MISSING",
            self.get_finding_codes(result),
        )

    def test_missing_remaining_calories(self):

        result = self.validate_result(
            context_overrides={
                "remaining_nutrients": {
                    "calories_kcal": None,
                },
            },
        )

        self.assertIn(
            "REMAINING_CALORIES_UNKNOWN",
            self.get_finding_codes(result),
        )

    def test_missing_candidate_calories(self):

        received = build_planner_result(
            food_facts_overrides={
                "calories_kcal": None,
            },
        )

        received.payload.pop(
            "estimated_calories_kcal",
            None,
        )

        result = self.validate_result(
            result=received,
        )

        self.assertIn(
            "FOOD_NUTRITION_UNKNOWN",
            self.get_finding_codes(result),
        )

        self.assertFalse(
            any(
                information.fact == "food.calories_kcal"
                and information.required
                for information in result.missing_information
            ),
        )

    def test_unverified_nutritional_data(self):

        for data_source in [
            "llm_estimate",
            "unknown",
        ]:

            with self.subTest(data_source=data_source):

                result = self.validate_result(
                    result=build_planner_result(
                        food_facts_overrides={
                            "data_source": data_source,
                        },
                    ),
                )

                self.assertIn(
                    "NUTRITION_DATA_UNVERIFIED",
                    self.get_finding_codes(result),
                )

                self.assertNotEqual(
                    result.status,
                    "approved",
                )


    # GROUP 8: EXECUTION ERRORS

    def test_rule_engine_execution_failure(self):

        with patch.object(
            self.agent,
            "_evaluate_rules",
            side_effect=RuntimeError(
                "Controlled rule evaluation failure.",
            ),
        ):

            result = self.validate_result()

        self.assertEqual(
            result.status,
            "error",
        )

        self.assertIn(
            "RULES_EVALUATION_ERROR",
            self.get_finding_codes(result),
        )

    def test_rule_failure_does_not_weaken_allergy_block(self):

        received = build_planner_result(
            food_facts_overrides={
                "ingredients": ["Oats", "Milk"],
                "allergens": ["Milk"],
            },
        )

        with patch.object(
            self.agent,
            "_evaluate_rules",
            side_effect=RuntimeError(
                "Controlled rule evaluation failure.",
            ),
        ):

            result = self.validate_result(
                result=received,
            )

        self.assertEqual(
            result.status,
            "blocked",
        )

        self.assertIn(
            "DIRECT_ALLERGEN_CONFLICT",
            self.get_finding_codes(result),
        )

        self.assertIn(
            "RULES_EVALUATION_ERROR",
            self.get_finding_codes(result),
        )


    # GROUP 9: RESULT HANDLING INTEGRATION

    def test_allergy_restriction_generates_exclusion(self):

        received = build_planner_result(
            food_facts_overrides={
                "ingredients": ["Oats", "Milk"],
                "allergens": ["Milk"],
            },
        )

        request = build_handling_request(
            build_validation_request([received]),
        )

        report = self.agent.run_with_report(
            request,
        )

        self.assertIsInstance(
            report,
            ResultHandlingReport,
        )

        decision = report.decisions[0]

        self.assertEqual(
            decision.validation_status,
            "blocked",
        )

        self.assertEqual(
            decision.usage_status,
            "excluded",
        )

        self.assertIn(
            "find_alternative",
            decision.actions,
        )

        self.assertNotIn(
            "use_result",
            decision.actions,
        )

        self.assertTrue(
            any(
                issue.category == "non_compliance"
                and issue.blocking
                for issue in report.issues
            ),
        )

    def test_rule_execution_error_generates_exclusion(self):

        request = build_handling_request(
            build_validation_request([
                build_planner_result(),
            ]),
        )

        with patch.object(
            self.agent,
            "_evaluate_rules",
            side_effect=RuntimeError(
                "Controlled rule evaluation failure.",
            ),
        ):

            report = self.agent.run_with_report(
                request,
            )

        decision = report.decisions[0]

        self.assertEqual(
            decision.usage_status,
            "excluded",
        )

        self.assertIn(
            "retry_evaluation",
            decision.actions,
        )

        self.assertTrue(
            any(
                issue.code == "RULES_EVALUATION_ERROR"
                and issue.category == "execution_error"
                and issue.blocking
                for issue in report.issues
            ),
        )

    def test_required_information_generates_request_action(self):

        received = build_planner_result(
            food_facts_overrides={
                "ingredients": None,
                "allergens": None,
            },
        )

        request = build_handling_request(
            build_validation_request([received]),
        )

        report = self.agent.run_with_report(
            request,
        )

        decision = report.decisions[0]

        self.assertEqual(
            decision.usage_status,
            "excluded",
        )

        self.assertIn(
            "request_information",
            decision.actions,
        )

        self.assertTrue(
            any(
                issue.category == "insufficient_information"
                and issue.blocking
                for issue in report.issues
            ),
        )


    # GROUP 10: TRACEABILITY AND DATA ISOLATION

    def test_rule_finding_traceability(self):

        result = self.validate_result(
            context_overrides={
                "food_restrictions": {
                    "unavailable_foods": ["Oatmeal"],
                },
            },
        )

        findings = [
            finding
            for finding in result.findings
            if finding.code == "FOOD_UNAVAILABLE"
            and finding.source == "rules"
        ]

        self.assertTrue(findings)

        for finding in findings:

            self.assertEqual(
                finding.affected_result_id,
                result.result_id,
            )

            self.assertEqual(
                finding.criterion,
                "CV02",
            )

            self.assertEqual(
                finding.metadata.get("rule_id"),
                "FOOD_002",
            )

    def test_original_request_remains_unchanged(self):

        request = build_validation_request([
            build_planner_result(),
        ])

        original_request = deepcopy(
            request.model_dump(),
        )

        self.agent.run(request)

        self.assertEqual(
            request.model_dump(),
            original_request,
        )

    def test_repeated_validation_is_consistent(self):

        request = build_validation_request([
            build_planner_result(),
        ])

        first_response = self.agent.run(request)
        second_response = self.agent.run(request)

        first = first_response.results[0]
        second = second_response.results[0]

        self.assertEqual(
            first.status,
            second.status,
        )

        self.assertEqual(
            first.findings,
            second.findings,
        )

        self.assertEqual(
            first.restrictions,
            second.restrictions,
        )

        self.assertEqual(
            first.missing_information,
            second.missing_information,
        )


if __name__ == "__main__":

    unittest.main()