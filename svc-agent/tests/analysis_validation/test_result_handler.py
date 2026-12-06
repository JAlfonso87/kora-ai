import unittest

from copy import deepcopy

from app.ai_module.agents.analysis_validation.result_handler import (
    ResultHandler,
)

from app.ai_module.agents.analysis_validation.handling_models import (
    ResultHandlingReport,
)

from tests.analysis_validation.fixtures import (
    build_planner_result,
    build_knowledge_result,
    build_vision_result,
    build_validation_request,
    build_handling_request,
    build_validated_result,
    build_validation_response,
    build_comparison,
    build_issue,
)


class ResultHandlerTests(unittest.TestCase):
    """Test result handling, restrictions and operational decisions."""

    def setUp(self):

        self.handler = ResultHandler()

    def build_finding(
        self,
        code,
        result_id="result_01",
        severity="warning",
        source="direct_validation",
        criterion="CV06",
        metadata=None,
    ):

        return {
            "criterion": criterion,
            "severity": severity,
            "code": code,
            "message": f"Controlled finding: {code}.",
            "source": source,
            "affected_result_id": result_id,
            "metadata": metadata or {},
        }

    def build_restriction(
        self,
        code,
        result_id="result_01",
        source="rules",
        blocking=True,
    ):

        return {
            "code": code,
            "message": f"Controlled restriction: {code}.",
            "source": source,
            "affected_result_id": result_id,
            "blocking": blocking,
        }

    def generate_report(
        self,
        received_results,
        validated_results,
        comparisons=None,
    ):

        request = build_handling_request(
            build_validation_request(
                received_results,
            ),
            comparisons,
        )

        validation_result = build_validation_response(
            validated_results,
        )

        original_request = deepcopy(
            request.model_dump(),
        )

        original_validation = deepcopy(
            validation_result.model_dump(),
        )

        report = self.handler.handle(
            request,
            validation_result,
        )

        self.assertEqual(
            request.model_dump(),
            original_request,
        )

        self.assertEqual(
            validation_result.model_dump(),
            original_validation,
        )

        self.assertEqual(
            report.validation_result,
            validation_result,
        )

        self.assertIsNot(
            report.validation_result,
            validation_result,
        )

        self.assert_report_consistency(report)

        return report

    def get_issue_codes(self, report):

        return {
            issue.code
            for issue in report.issues
        }

    def get_decisions(self, report):

        return {
            decision.result_id: decision
            for decision in report.decisions
        }

    def assert_report_consistency(self, report):

        self.assertIsInstance(
            report,
            ResultHandlingReport,
        )

        self.assertEqual(
            len(report.decisions),
            len(report.validation_result.results),
        )

        decisions = self.get_decisions(report)

        for result in report.validation_result.results:

            self.assertIn(
                result.result_id,
                decisions,
            )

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

        restored = ResultHandlingReport.model_validate_json(
            report.model_dump_json(),
        )

        self.assertEqual(
            restored,
            report,
        )


    # GROUP 1: INDIVIDUAL ISSUE HANDLING

    def test_validation_status_fallbacks(self):

        test_cases = [
            (
                "approved",
                "usable",
                None,
                ["use_result"],
            ),
            (
                "approved_with_warnings",
                "review_required",
                "VALIDATION_STATUS_WARNING",
                ["review_result"],
            ),
            (
                "insufficient_information",
                "excluded",
                "VALIDATION_STATUS_INSUFFICIENT",
                [
                    "exclude_result",
                    "request_information",
                ],
            ),
            (
                "blocked",
                "excluded",
                "VALIDATION_STATUS_BLOCKED",
                [
                    "exclude_result",
                    "review_result",
                ],
            ),
            (
                "error",
                "excluded",
                "VALIDATION_STATUS_ERROR",
                [
                    "exclude_result",
                    "review_result",
                ],
            ),
        ]

        for status, usage, code, actions in test_cases:

            with self.subTest(status=status):

                report = self.generate_report(
                    [build_planner_result()],
                    [
                        build_validated_result(
                            status=status,
                        ),
                    ],
                )

                decision = report.decisions[0]

                self.assertEqual(
                    decision.usage_status,
                    usage,
                )

                self.assertEqual(
                    decision.actions,
                    actions,
                )

                expected_codes = (
                    {code}
                    if code is not None
                    else set()
                )

                self.assertEqual(
                    self.get_issue_codes(report),
                    expected_codes,
                )

    def test_critical_finding_without_restriction(self):

        finding = self.build_finding(
            code="DIRECT_ALLERGEN_CONFLICT",
            severity="critical",
            criterion="CV02",
        )

        validated = build_validated_result(
            status="blocked",
            overrides={
                "findings": [finding],
            },
        )

        report = self.generate_report(
            [build_planner_result()],
            [validated],
        )

        self.assertEqual(
            len(report.issues),
            1,
        )

        issue = report.issues[0]

        self.assertEqual(
            issue.category,
            "non_compliance",
        )

        self.assertEqual(
            issue.severity,
            "critical",
        )

        self.assertTrue(issue.blocking)

        self.assertEqual(
            report.decisions[0].actions,
            [
                "exclude_result",
                "find_alternative",
            ],
        )

    def test_associated_finding_and_restriction(self):

        finding = self.build_finding(
            code="FOOD_UNAVAILABLE",
            severity="constraint",
            source="rules",
            criterion="CV02",
            metadata={
                "rule_id": "FOOD_002",
            },
        )

        restriction = self.build_restriction(
            code="FOOD_UNAVAILABLE",
        )

        validated = build_validated_result(
            status="blocked",
            overrides={
                "findings": [finding],
                "restrictions": [restriction],
            },
        )

        report = self.generate_report(
            [build_planner_result()],
            [validated],
        )

        self.assertEqual(
            len(report.issues),
            1,
        )

        issue = report.issues[0]

        self.assertTrue(issue.blocking)

        self.assertEqual(
            issue.code,
            "FOOD_UNAVAILABLE",
        )

        self.assertEqual(
            issue.metadata["finding_metadata"],
            {"rule_id": "FOOD_002"},
        )

        self.assertEqual(
            issue.metadata["restriction_message"],
            restriction["message"],
        )

    def test_negative_bayesian_recommendation(self):

        finding = self.build_finding(
            code="BAYES_NEGATIVE_RECOMMENDATION",
            severity="constraint",
            source="bayes",
            criterion="CV07",
        )

        restriction = self.build_restriction(
            code="BAYES_NEGATIVE_RECOMMENDATION",
            source="bayes",
            blocking=False,
        )

        validated = build_validated_result(
            status="approved_with_warnings",
            overrides={
                "findings": [finding],
                "restrictions": [restriction],
            },
        )

        report = self.generate_report(
            [build_planner_result()],
            [validated],
        )

        self.assertEqual(
            len(report.issues),
            1,
        )

        self.assertEqual(
            report.issues[0].category,
            "warning",
        )

        self.assertFalse(
            report.issues[0].blocking,
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "review_required",
        )

    def test_warning_and_error_classification(self):

        test_cases = [
            (
                "BAYES_LOW_CONFIDENCE",
                "bayes",
                "approved_with_warnings",
                "warning",
                False,
            ),
            (
                "BAYES_EVIDENCE_CONFLICT",
                "direct_validation",
                "approved_with_warnings",
                "contradiction",
                False,
            ),
            (
                "CANDIDATE_CALORIE_CONFLICT",
                "direct_validation",
                "insufficient_information",
                "contradiction",
                True,
            ),
            (
                "RULES_EVALUATION_ERROR",
                "rules",
                "error",
                "execution_error",
                True,
            ),
            (
                "BAYES_EXECUTION_ERROR",
                "bayes",
                "approved_with_warnings",
                "execution_error",
                False,
            ),
            (
                "UNKNOWN_WARNING_CODE",
                "direct_validation",
                "approved_with_warnings",
                "warning",
                False,
            ),
        ]

        for (
            code,
            source,
            status,
            category,
            blocking,
        ) in test_cases:

            with self.subTest(code=code):

                validated = build_validated_result(
                    status=status,
                    overrides={
                        "findings": [
                            self.build_finding(
                                code=code,
                                source=source,
                            ),
                        ],
                    },
                )

                report = self.generate_report(
                    [build_planner_result()],
                    [validated],
                )

                self.assertEqual(
                    len(report.issues),
                    1,
                )

                issue = report.issues[0]

                self.assertEqual(
                    issue.code,
                    code,
                )

                self.assertEqual(
                    issue.category,
                    category,
                )

                self.assertEqual(
                    issue.source,
                    source,
                )

                self.assertIs(
                    issue.blocking,
                    blocking,
                )


    # GROUP 2: INFORMATION HANDLING

    def test_required_information_is_preserved(self):

        validated = build_validated_result(
            status="insufficient_information",
            overrides={
                "findings": [
                    self.build_finding(
                        code="FOOD_INGREDIENTS_UNVERIFIED",
                        severity="missing_information",
                        criterion="CV02",
                    ),
                ],
                "missing_information": [
                    {
                        "fact": "food.ingredients",
                        "reason": "Required for allergy validation.",
                        "affected_result_id": "result_01",
                        "required": True,
                    },
                    {
                        "fact": "food.allergens",
                        "reason": "Required for allergen validation.",
                        "affected_result_id": "result_01",
                        "required": True,
                    },
                ],
            },
        )

        report = self.generate_report(
            [build_planner_result()],
            [validated],
        )

        self.assertEqual(
            len(report.issues),
            3,
        )

        missing_facts = {
            issue.metadata["fact"]
            for issue in report.issues
            if issue.code == "REQUIRED_INFORMATION_MISSING"
        }

        self.assertEqual(
            missing_facts,
            {
                "food.ingredients",
                "food.allergens",
            },
        )

        self.assertTrue(
            all(
                issue.blocking
                for issue in report.issues
            ),
        )

        self.assertEqual(
            report.decisions[0].actions,
            [
                "exclude_result",
                "request_information",
            ],
        )

    def test_non_blocking_issue_does_not_explain_blocked_status(self):

        validated = build_validated_result(
            status="blocked",
            overrides={
                "findings": [
                    self.build_finding(
                        code="BAYES_LOW_CONFIDENCE",
                        source="bayes",
                    ),
                ],
            },
        )

        report = self.generate_report(
            [build_planner_result()],
            [validated],
        )

        self.assertEqual(
            self.get_issue_codes(report),
            {
                "BAYES_LOW_CONFIDENCE",
                "VALIDATION_STATUS_BLOCKED",
            },
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "excluded",
        )

    def test_optional_information_requires_review(self):

        validated = build_validated_result(
            status="approved_with_warnings",
            overrides={
                "missing_information": [
                    {
                        "fact": "food.calories_kcal",
                        "reason": "Additional nutritional information.",
                        "affected_result_id": "result_01",
                        "required": False,
                    },
                ],
            },
        )

        report = self.generate_report(
            [build_planner_result()],
            [validated],
        )

        self.assertEqual(
            len(report.issues),
            1,
        )

        self.assertEqual(
            report.issues[0].code,
            "OPTIONAL_INFORMATION_MISSING",
        )

        self.assertFalse(
            report.issues[0].blocking,
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "review_required",
        )

        self.assertEqual(
            report.decisions[0].actions,
            [
                "request_information",
                "review_result",
            ],
        )


    # GROUP 3: CROSS-RESULT COMPARISONS

    def test_independent_results_are_not_compared(self):

        report = self.generate_report(
            [
                build_planner_result(
                    "result_01",
                    calories_kcal=350,
                ),
                build_planner_result(
                    "result_02",
                    calories_kcal=500,
                ),
            ],
            [
                build_validated_result("result_01"),
                build_validated_result("result_02"),
            ],
        )

        self.assertEqual(
            report.issues,
            [],
        )

        self.assertTrue(
            all(
                decision.usage_status == "usable"
                for decision in report.decisions
            ),
        )

    def test_cross_result_calorie_conflict(self):

        report = self.generate_report(
            [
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
            [
                build_validated_result("result_01"),
                build_validated_result("result_02"),
                build_validated_result(
                    "result_03",
                    source_agent="knowledge",
                ),
            ],
            [build_comparison()],
        )

        self.assertEqual(
            report.validation_result.status,
            "approved",
        )

        self.assertEqual(
            len(report.issues),
            1,
        )

        issue = report.issues[0]

        self.assertEqual(
            issue.code,
            "CROSS_RESULT_CALORIE_CONFLICT",
        )

        self.assertEqual(
            issue.affected_result_ids,
            ["result_01", "result_02"],
        )

        self.assertTrue(issue.blocking)

        self.assertEqual(
            issue.metadata["details"]["difference_kcal"],
            150,
        )

        decisions = self.get_decisions(report)

        for result_id in ["result_01", "result_02"]:

            self.assertEqual(
                decisions[result_id].usage_status,
                "excluded",
            )

            self.assertEqual(
                decisions[result_id].actions,
                [
                    "exclude_result",
                    "resolve_conflict",
                ],
            )

        self.assertEqual(
            decisions["result_03"].usage_status,
            "usable",
        )

    def test_calorie_comparison_tolerance(self):

        test_cases = [
            (350, False),
            (350.5, False),
            (351, False),
            (351.1, True),
        ]

        for calories, expected_conflict in test_cases:

            with self.subTest(calories=calories):

                report = self.generate_report(
                    [
                        build_planner_result(
                            "result_01",
                            calories_kcal=350,
                        ),
                        build_planner_result(
                            "result_02",
                            calories_kcal=calories,
                        ),
                    ],
                    [
                        build_validated_result("result_01"),
                        build_validated_result("result_02"),
                    ],
                    [build_comparison()],
                )

                self.assertEqual(
                    "CROSS_RESULT_CALORIE_CONFLICT"
                    in self.get_issue_codes(report),
                    expected_conflict,
                )

                expected_usage = (
                    "excluded"
                    if expected_conflict
                    else "usable"
                )

                self.assertTrue(
                    all(
                        decision.usage_status
                        == expected_usage
                        for decision in report.decisions
                    ),
                )

    def test_missing_comparison_information(self):

        received = build_planner_result(
            "result_02",
            food_facts_overrides={
                "calories_kcal": None,
            },
        )

        received.payload.pop(
            "estimated_calories_kcal",
            None,
        )

        report = self.generate_report(
            [
                build_planner_result("result_01"),
                received,
            ],
            [
                build_validated_result("result_01"),
                build_validated_result("result_02"),
            ],
            [build_comparison()],
        )

        self.assertEqual(
            self.get_issue_codes(report),
            {"COMPARISON_INFORMATION_UNAVAILABLE"},
        )

        self.assertFalse(
            report.issues[0].blocking,
        )

        self.assertTrue(
            all(
                decision.usage_status == "review_required"
                for decision in report.decisions
            ),
        )

    def test_reverse_comparison_order(self):

        received = [
            build_planner_result(
                "result_01",
                calories_kcal=350,
            ),
            build_planner_result(
                "result_02",
                calories_kcal=500,
            ),
        ]

        validated = [
            build_validated_result("result_01"),
            build_validated_result("result_02"),
        ]

        first_report = self.generate_report(
            received,
            validated,
            [build_comparison()],
        )

        second_report = self.generate_report(
            received,
            validated,
            [
                build_comparison(
                    first_result_id="result_02",
                    second_result_id="result_01",
                ),
            ],
        )

        self.assertEqual(
            first_report,
            second_report,
        )

    def test_cross_result_vision_conflict(self):

        report = self.generate_report(
            [
                build_vision_result(
                    "result_01",
                    food_name="Apple",
                ),
                build_vision_result(
                    "result_02",
                    food_name="Banana",
                ),
            ],
            [
                build_validated_result(
                    "result_01",
                    source_agent="vision",
                ),
                build_validated_result(
                    "result_02",
                    source_agent="vision",
                ),
            ],
            [
                build_comparison(
                    comparison_type="same_image_identification",
                    scope_id="image_001",
                ),
            ],
        )

        self.assertEqual(
            self.get_issue_codes(report),
            {"CROSS_RESULT_VISION_CONFLICT"},
        )

        self.assertTrue(
            report.issues[0].blocking,
        )

        self.assertTrue(
            all(
                decision.usage_status == "excluded"
                for decision in report.decisions
            ),
        )

    def test_multiple_vision_predictions_are_inconclusive(self):

        received = build_vision_result(
            "result_01",
            food_name="Apple",
        )

        received.payload["predictions"].append({
            "food": "Banana",
            "score": 1.0,
            "score_type": "svm_decision_score",
        })

        report = self.generate_report(
            [
                received,
                build_vision_result(
                    "result_02",
                    food_name="Apple",
                ),
            ],
            [
                build_validated_result(
                    "result_01",
                    source_agent="vision",
                ),
                build_validated_result(
                    "result_02",
                    source_agent="vision",
                ),
            ],
            [
                build_comparison(
                    comparison_type="same_image_identification",
                    scope_id="image_001",
                ),
            ],
        )

        self.assertEqual(
            self.get_issue_codes(report),
            {"COMPARISON_INFORMATION_UNAVAILABLE"},
        )

        self.assertFalse(
            report.issues[0].blocking,
        )

        self.assertTrue(
            all(
                decision.usage_status == "review_required"
                for decision in report.decisions
            ),
        )


    # GROUP 4: SHARED RESTRICTIONS

    def test_shared_blocking_restriction(self):

        blocked = build_validated_result(
            result_id="result_02",
            status="blocked",
            overrides={
                "findings": [
                    self.build_finding(
                        code="DIRECT_ALLERGEN_CONFLICT",
                        result_id="result_02",
                        severity="critical",
                        criterion="CV02",
                    ),
                ],
            },
        )

        report = self.generate_report(
            [
                build_planner_result("result_01"),
                build_planner_result(
                    "result_02",
                    food_facts_overrides={
                        "ingredients": ["Oats", "Milk"],
                        "allergens": ["Milk"],
                    },
                ),
            ],
            [
                build_validated_result("result_01"),
                blocked,
            ],
            [
                build_comparison(
                    comparison_type="same_candidate_restrictions",
                    scope_id="candidate_001",
                ),
            ],
        )

        self.assertIn(
            "CROSS_RESULT_BLOCKING_RESTRICTION",
            self.get_issue_codes(report),
        )

        self.assertTrue(
            all(
                decision.usage_status == "excluded"
                for decision in report.decisions
            ),
        )

        self.assertTrue(
            all(
                "find_alternative" in decision.actions
                for decision in report.decisions
            ),
        )

    def test_bayesian_block_is_not_automatically_transferred(self):

        blocked = build_validated_result(
            result_id="result_02",
            status="blocked",
            overrides={
                "findings": [
                    self.build_finding(
                        code="BAYES_SAFETY_BLOCK",
                        result_id="result_02",
                        severity="critical",
                        source="bayes",
                        criterion="CV07",
                    ),
                ],
            },
        )

        report = self.generate_report(
            [
                build_planner_result("result_01"),
                build_planner_result("result_02"),
            ],
            [
                build_validated_result("result_01"),
                blocked,
            ],
            [
                build_comparison(
                    comparison_type="same_candidate_restrictions",
                    scope_id="candidate_001",
                ),
            ],
        )

        self.assertNotIn(
            "CROSS_RESULT_BLOCKING_RESTRICTION",
            self.get_issue_codes(report),
        )

        self.assertIn(
            "COMPARISON_INFORMATION_UNAVAILABLE",
            self.get_issue_codes(report),
        )

        decisions = self.get_decisions(report)

        self.assertEqual(
            decisions["result_01"].usage_status,
            "review_required",
        )

        self.assertEqual(
            decisions["result_02"].usage_status,
            "excluded",
        )


    # GROUP 5: INPUT CORRESPONDENCE

    def test_mismatched_validation_response_rejected(self):

        request = build_handling_request(
            build_validation_request([
                build_planner_result("result_01"),
            ]),
        )

        test_cases = [
            build_validation_response(
                [
                    build_validated_result("result_01"),
                ],
                query="Different query.",
            ),
            build_validation_response([
                build_validated_result("result_02"),
            ]),
            build_validation_response([
                build_validated_result(
                    "result_01",
                    source_agent="knowledge",
                ),
            ]),
        ]

        for index, response in enumerate(test_cases):

            with self.subTest(case=index):

                with self.assertRaises(ValueError):

                    self.handler.handle(
                        request,
                        response,
                    )


    # GROUP 6: CORRECTIVE ACTIONS

    def test_corrective_action_priority_and_uniqueness(self):

        validated = build_validated_result(
            status="blocked",
        )

        issues = [
            build_issue(
                code="DIRECT_ALLERGEN_CONFLICT",
                category="non_compliance",
                severity="critical",
                blocking=True,
            ),
            build_issue(
                code="CANDIDATE_CALORIE_CONFLICT",
                category="contradiction",
                blocking=True,
            ),
            build_issue(
                code="REQUIRED_INFORMATION_MISSING",
                category="insufficient_information",
                severity="missing_information",
                blocking=True,
            ),
            build_issue(
                code="RULES_EVALUATION_ERROR",
                category="execution_error",
                blocking=True,
            ),
            build_issue(
                code="BAYES_MODEL_LIMITATION",
                category="warning",
            ),
        ]

        issues.append(
            issues[0].model_copy(deep=True),
        )

        decision = self.handler._build_handling_decision(
            validated,
            issues,
        )

        self.assertEqual(
            decision.usage_status,
            "excluded",
        )

        self.assertEqual(
            decision.actions,
            [
                "exclude_result",
                "resolve_conflict",
                "request_information",
                "find_alternative",
                "retry_evaluation",
                "review_result",
            ],
        )

        reversed_decision = (
            self.handler._build_handling_decision(
                validated,
                list(reversed(issues)),
            )
        )

        self.assertEqual(
            decision,
            reversed_decision,
        )


    # GROUP 7: ISSUE CONSOLIDATION

    def test_exact_duplicates_are_consolidated(self):

        first_issue = build_issue(
            code="REQUIRED_INFORMATION_MISSING",
            category="insufficient_information",
            severity="missing_information",
            blocking=True,
            metadata={
                "fact": "food.ingredients",
            },
        )

        second_issue = build_issue(
            code="REQUIRED_INFORMATION_MISSING",
            category="insufficient_information",
            severity="missing_information",
            blocking=True,
            metadata={
                "fact": "food.allergens",
            },
        )

        issues = [
            first_issue,
            first_issue.model_copy(deep=True),
            second_issue,
        ]

        consolidated = self.handler._consolidate_issues(
            issues,
        )

        self.assertEqual(
            len(consolidated),
            2,
        )

        self.assertEqual(
            consolidated,
            [
                first_issue,
                second_issue,
            ],
        )

    def test_affected_identifiers_are_normalized(self):

        first_issue = build_issue(
            affected_result_ids=[
                "result_01",
                "result_02",
            ],
        )

        second_issue = build_issue(
            affected_result_ids=[
                "result_02",
                "result_01",
            ],
        )

        consolidated = self.handler._consolidate_issues([
            first_issue,
            second_issue,
        ])

        self.assertEqual(
            len(consolidated),
            1,
        )

        self.assertEqual(
            consolidated[0].affected_result_ids,
            ["result_01", "result_02"],
        )

        self.assertEqual(
            second_issue.affected_result_ids,
            ["result_02", "result_01"],
        )


    # GROUP 8: REPORT CONSISTENCY AND DATA ISOLATION

    def test_report_data_remains_independent(self):

        validated = build_validated_result(
            status="approved_with_warnings",
            overrides={
                "findings": [
                    self.build_finding(
                        code="BAYES_LOW_CONFIDENCE",
                        source="bayes",
                        metadata={
                            "details": {
                                "evidence": ["controlled_signal"],
                            },
                        },
                    ),
                ],
            },
        )

        request = build_handling_request(
            build_validation_request([
                build_planner_result(),
            ]),
        )

        response = build_validation_response([
            validated,
        ])

        original_request = deepcopy(
            request.model_dump(),
        )

        original_response = deepcopy(
            response.model_dump(),
        )

        report = self.handler.handle(
            request,
            response,
        )

        report.validation_result.results[0].summary = (
            "Modified report summary."
        )

        report.issues[0].metadata[
            "finding_metadata"
        ]["details"]["evidence"].append(
            "modified",
        )

        self.assertEqual(
            request.model_dump(),
            original_request,
        )

        self.assertEqual(
            response.model_dump(),
            original_response,
        )

        self.assertEqual(
            report.validation_result.results[0]
                .findings[0].metadata["details"]["evidence"],
            ["controlled_signal"],
        )

    def test_repeated_report_generation_is_deterministic(self):

        request = build_handling_request(
            build_validation_request([
                build_planner_result(
                    "result_01",
                    calories_kcal=350,
                ),
                build_planner_result(
                    "result_02",
                    calories_kcal=500,
                ),
            ]),
            [build_comparison()],
        )

        response = build_validation_response([
            build_validated_result("result_01"),
            build_validated_result("result_02"),
        ])

        first_report = self.handler.handle(
            request,
            response,
        )

        second_report = self.handler.handle(
            request,
            response,
        )

        self.assertEqual(
            first_report,
            second_report,
        )

        self.assertIsNot(
            first_report,
            second_report,
        )

        self.assert_report_consistency(
            first_report,
        )

        self.assert_report_consistency(
            second_report,
        )


if __name__ == "__main__":

    unittest.main()