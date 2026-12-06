import unittest

from copy import deepcopy

from pydantic import ValidationError

from app.ai_module.agents.analysis_validation.handling_models import (
    ResultComparison,
    ResultHandlingRequest,
    ResultIssue,
    ResultHandlingDecision,
    ResultHandlingReport,
    RESULT_USAGE_BY_STATUS,
    RESULT_USAGE_PRIORITY,
)

from tests.analysis_validation.fixtures import (
    build_planner_result,
    build_validation_request,
    build_handling_request,
    build_validated_result,
    build_validation_response,
    build_comparison,
    build_issue,
)


class ResultComparisonTests(unittest.TestCase):
    """Test explicit result comparison contracts."""

    def test_valid_comparison(self):

        comparison = build_comparison()

        self.assertIsInstance(
            comparison,
            ResultComparison,
        )

        self.assertEqual(
            comparison.first_result_id,
            "result_01",
        )

        self.assertEqual(
            comparison.second_result_id,
            "result_02",
        )

    def test_supported_comparison_types(self):

        comparison_types = [
            "same_food_calories",
            "same_image_identification",
            "same_candidate_restrictions",
        ]

        for comparison_type in comparison_types:

            with self.subTest(
                comparison_type=comparison_type,
            ):

                comparison = build_comparison(
                    comparison_type=comparison_type,
                )

                self.assertEqual(
                    comparison.comparison_type,
                    comparison_type,
                )

    def test_unsupported_comparison_type_rejected(self):

        with self.assertRaises(ValidationError):

            build_comparison(
                comparison_type="unsupported",
            )

    def test_self_comparison_rejected(self):

        with self.assertRaises(ValidationError):

            build_comparison(
                first_result_id="result_01",
                second_result_id="result_01",
            )

    def test_empty_result_identifiers_rejected(self):

        for field in [
            "first_result_id",
            "second_result_id",
        ]:

            with self.subTest(field=field):

                data = build_comparison().model_dump()
                data[field] = " "

                with self.assertRaises(ValidationError):

                    ResultComparison.model_validate(data)

    def test_empty_scope_identifier_rejected(self):

        with self.assertRaises(ValidationError):

            build_comparison(scope_id=" ")

    def test_json_serialization(self):

        comparison = build_comparison()

        restored = ResultComparison.model_validate_json(
            comparison.model_dump_json(),
        )

        self.assertEqual(restored, comparison)


class ResultHandlingRequestTests(unittest.TestCase):
    """Test result handling request integrity."""

    def setUp(self):

        self.validation_request = build_validation_request([
            build_planner_result("result_01"),
            build_planner_result("result_02"),
            build_planner_result("result_03"),
        ])

        self.comparison = build_comparison()

    def test_request_without_comparisons(self):

        request = build_handling_request(
            self.validation_request,
        )

        self.assertEqual(
            request.comparisons,
            [],
        )

    def test_valid_request_with_comparison(self):

        request = build_handling_request(
            self.validation_request,
            [self.comparison],
        )

        self.assertIsInstance(
            request,
            ResultHandlingRequest,
        )

        self.assertEqual(
            request.comparisons,
            [self.comparison],
        )

    def test_unknown_comparison_result_rejected(self):

        comparison = build_comparison(
            second_result_id="unknown_result",
        )

        with self.assertRaises(ValidationError):

            build_handling_request(
                self.validation_request,
                [comparison],
            )

    def test_duplicate_comparison_rejected(self):

        with self.assertRaises(ValidationError):

            build_handling_request(
                self.validation_request,
                [
                    self.comparison,
                    self.comparison.model_copy(deep=True),
                ],
            )

    def test_reverse_duplicate_comparison_rejected(self):

        reverse_comparison = build_comparison(
            first_result_id="result_02",
            second_result_id="result_01",
        )

        with self.assertRaises(ValidationError):

            build_handling_request(
                self.validation_request,
                [
                    self.comparison,
                    reverse_comparison,
                ],
            )

    def test_duplicate_comparison_with_different_scope_rejected(self):

        comparison = build_comparison(
            scope_id="food_portion_002",
        )

        with self.assertRaises(ValidationError):

            build_handling_request(
                self.validation_request,
                [
                    self.comparison,
                    comparison,
                ],
            )

    def test_different_comparison_types_accepted(self):

        comparison = build_comparison(
            comparison_type="same_candidate_restrictions",
            scope_id="candidate_001",
        )

        request = build_handling_request(
            self.validation_request,
            [
                self.comparison,
                comparison,
            ],
        )

        self.assertEqual(
            len(request.comparisons),
            2,
        )

    def test_different_result_pairs_accepted(self):

        comparison = build_comparison(
            first_result_id="result_02",
            second_result_id="result_03",
        )

        request = build_handling_request(
            self.validation_request,
            [
                self.comparison,
                comparison,
            ],
        )

        self.assertEqual(
            len(request.comparisons),
            2,
        )

    def test_request_data_isolation(self):

        original_request = deepcopy(
            self.validation_request.model_dump(),
        )

        original_comparison = deepcopy(
            self.comparison.model_dump(),
        )

        request = build_handling_request(
            self.validation_request,
            [self.comparison],
        )

        request.validation_request.results[0].payload[
            "candidate_food"
        ] = "Modified food"

        request.comparisons[0].scope_id = (
            "modified_scope"
        )

        self.assertEqual(
            self.validation_request.model_dump(),
            original_request,
        )

        self.assertEqual(
            self.comparison.model_dump(),
            original_comparison,
        )

    def test_json_serialization(self):

        request = build_handling_request(
            self.validation_request,
            [self.comparison],
        )

        restored = ResultHandlingRequest.model_validate_json(
            request.model_dump_json(),
        )

        self.assertEqual(restored, request)


class ResultIssueTests(unittest.TestCase):
    """Test structured issue contracts."""

    def test_valid_issue(self):

        issue = build_issue()

        self.assertIsInstance(
            issue,
            ResultIssue,
        )

        self.assertFalse(issue.blocking)

        self.assertEqual(
            issue.category,
            "warning",
        )

    def test_supported_issue_categories(self):

        categories = [
            "non_compliance",
            "contradiction",
            "insufficient_information",
            "warning",
            "execution_error",
        ]

        for category in categories:

            with self.subTest(category=category):

                issue = build_issue(
                    category=category,
                )

                self.assertEqual(
                    issue.category,
                    category,
                )

    def test_invalid_issue_category_rejected(self):

        with self.assertRaises(ValidationError):

            build_issue(
                category="unsupported",
            )

    def test_invalid_issue_severity_rejected(self):

        with self.assertRaises(ValidationError):

            build_issue(
                severity="unsupported",
            )

    def test_invalid_issue_source_rejected(self):

        with self.assertRaises(ValidationError):

            build_issue(
                source="unsupported",
            )

    def test_critical_blocking_issue_accepted(self):

        issue = build_issue(
            category="non_compliance",
            severity="critical",
            blocking=True,
        )

        self.assertTrue(issue.blocking)

    def test_non_blocking_critical_issue_rejected(self):

        with self.assertRaises(ValidationError):

            build_issue(
                severity="critical",
                blocking=False,
            )

    def test_empty_affected_results_rejected(self):

        with self.assertRaises(ValidationError):

            build_issue(
                affected_result_ids=[],
            )

    def test_duplicate_affected_results_rejected(self):

        with self.assertRaises(ValidationError):

            build_issue(
                affected_result_ids=[
                    "result_01",
                    "result_01",
                ],
            )

    def test_multiple_affected_results_accepted(self):

        issue = build_issue(
            affected_result_ids=[
                "result_01",
                "result_02",
            ],
        )

        self.assertEqual(
            len(issue.affected_result_ids),
            2,
        )

    def test_empty_issue_code_rejected(self):

        with self.assertRaises(ValidationError):

            build_issue(code=" ")

    def test_metadata_data_isolation(self):

        metadata = {
            "details": {
                "facts": ["food.ingredients"],
            },
        }

        original_metadata = deepcopy(metadata)

        issue = build_issue(
            metadata=metadata,
        )

        issue.metadata[
            "details"
        ]["facts"].append("modified")

        self.assertEqual(
            metadata,
            original_metadata,
        )

    def test_json_serialization(self):

        issue = build_issue(
            metadata={
                "scope_id": "scope_001",
            },
        )

        restored = ResultIssue.model_validate_json(
            issue.model_dump_json(),
        )

        self.assertEqual(restored, issue)


class ResultUsageClassificationTests(unittest.TestCase):
    """Test validation-to-usage status mappings."""

    def test_usage_status_mapping(self):

        expected = {
            "approved": "usable",
            "approved_with_warnings": "review_required",
            "insufficient_information": "excluded",
            "blocked": "excluded",
            "error": "excluded",
        }

        self.assertEqual(
            RESULT_USAGE_BY_STATUS,
            expected,
        )

    def test_usage_status_priority(self):

        self.assertLess(
            RESULT_USAGE_PRIORITY["usable"],
            RESULT_USAGE_PRIORITY["review_required"],
        )

        self.assertLess(
            RESULT_USAGE_PRIORITY["review_required"],
            RESULT_USAGE_PRIORITY["excluded"],
        )


class ResultHandlingDecisionTests(unittest.TestCase):
    """Test individual result handling decisions."""

    def build_decision(
        self,
        validation_status="approved",
        usage_status="usable",
        actions=None,
    ):

        return ResultHandlingDecision(
            result_id="result_01",
            validation_status=validation_status,
            usage_status=usage_status,
            actions=(
                actions
                if actions is not None
                else ["use_result"]
            ),
        )

    def test_approved_result_is_usable(self):

        decision = self.build_decision()

        self.assertEqual(
            decision.usage_status,
            "usable",
        )

    def test_warning_result_requires_review(self):

        decision = self.build_decision(
            validation_status="approved_with_warnings",
            usage_status="review_required",
            actions=["review_result"],
        )

        self.assertEqual(
            decision.usage_status,
            "review_required",
        )

    def test_non_approved_results_are_excluded(self):

        statuses = [
            "blocked",
            "insufficient_information",
            "error",
        ]

        for status in statuses:

            with self.subTest(status=status):

                decision = self.build_decision(
                    validation_status=status,
                    usage_status="excluded",
                    actions=["exclude_result"],
                )

                self.assertEqual(
                    decision.usage_status,
                    "excluded",
                )

    def test_approved_result_can_require_review(self):

        decision = self.build_decision(
            usage_status="review_required",
            actions=["review_result"],
        )

        self.assertEqual(
            decision.validation_status,
            "approved",
        )

    def test_approved_result_can_be_excluded(self):

        decision = self.build_decision(
            usage_status="excluded",
            actions=[
                "exclude_result",
                "resolve_conflict",
            ],
        )

        self.assertEqual(
            decision.validation_status,
            "approved",
        )

        self.assertEqual(
            decision.usage_status,
            "excluded",
        )

    def test_warning_result_can_be_excluded(self):

        decision = self.build_decision(
            validation_status="approved_with_warnings",
            usage_status="excluded",
            actions=["exclude_result"],
        )

        self.assertEqual(
            decision.usage_status,
            "excluded",
        )

    def test_warning_status_cannot_become_usable(self):

        with self.assertRaises(ValidationError):

            self.build_decision(
                validation_status="approved_with_warnings",
            )

    def test_excluded_status_cannot_be_weakened(self):

        statuses = [
            "blocked",
            "insufficient_information",
            "error",
        ]

        usage_options = [
            ("usable", ["use_result"]),
            ("review_required", ["review_result"]),
        ]

        for status in statuses:

            for usage_status, actions in usage_options:

                with self.subTest(
                    status=status,
                    usage_status=usage_status,
                ):

                    with self.assertRaises(ValidationError):

                        self.build_decision(
                            validation_status=status,
                            usage_status=usage_status,
                            actions=actions,
                        )

    def test_empty_actions_rejected(self):

        with self.assertRaises(ValidationError):

            self.build_decision(actions=[])

    def test_duplicate_actions_rejected(self):

        with self.assertRaises(ValidationError):

            self.build_decision(
                usage_status="review_required",
                actions=[
                    "review_result",
                    "review_result",
                ],
            )

    def test_missing_mandatory_action_rejected(self):

        test_cases = [
            ("usable", ["review_result"]),
            ("review_required", ["request_information"]),
            ("excluded", ["resolve_conflict"]),
        ]

        for usage_status, actions in test_cases:

            with self.subTest(
                usage_status=usage_status,
            ):

                with self.assertRaises(ValidationError):

                    self.build_decision(
                        usage_status=usage_status,
                        actions=actions,
                    )

    def test_non_usable_result_cannot_be_used_directly(self):

        test_cases = [
            (
                "review_required",
                ["review_result", "use_result"],
            ),
            (
                "excluded",
                ["exclude_result", "use_result"],
            ),
        ]

        for usage_status, actions in test_cases:

            with self.subTest(
                usage_status=usage_status,
            ):

                with self.assertRaises(ValidationError):

                    self.build_decision(
                        usage_status=usage_status,
                        actions=actions,
                    )

    def test_usable_result_cannot_have_pending_actions(self):

        with self.assertRaises(ValidationError):

            self.build_decision(
                actions=[
                    "use_result",
                    "request_information",
                ],
            )

    def test_exclusion_requires_excluded_usage_status(self):

        with self.assertRaises(ValidationError):

            self.build_decision(
                usage_status="review_required",
                actions=[
                    "review_result",
                    "exclude_result",
                ],
            )

    def test_unsupported_action_rejected(self):

        with self.assertRaises(ValidationError):

            self.build_decision(
                usage_status="excluded",
                actions=[
                    "exclude_result",
                    "unsupported_action",
                ],
            )

    def test_json_serialization(self):

        decision = self.build_decision(
            usage_status="excluded",
            actions=[
                "exclude_result",
                "resolve_conflict",
            ],
        )

        restored = (
            ResultHandlingDecision.model_validate_json(
                decision.model_dump_json(),
            )
        )

        self.assertEqual(restored, decision)


class ResultHandlingReportTests(unittest.TestCase):
    """Test structured result handling report consistency."""

    def setUp(self):

        self.validation_result = build_validation_response([
            build_validated_result(
                result_id="result_01",
                status="approved",
            ),
            build_validated_result(
                result_id="result_02",
                status="blocked",
            ),
        ])

        self.approved_decision = ResultHandlingDecision(
            result_id="result_01",
            validation_status="approved",
            usage_status="usable",
            actions=["use_result"],
        )

        self.review_decision = ResultHandlingDecision(
            result_id="result_01",
            validation_status="approved",
            usage_status="review_required",
            actions=["review_result"],
        )

        self.excluded_decision = ResultHandlingDecision(
            result_id="result_01",
            validation_status="approved",
            usage_status="excluded",
            actions=["exclude_result"],
        )

        self.blocked_decision = ResultHandlingDecision(
            result_id="result_02",
            validation_status="blocked",
            usage_status="excluded",
            actions=["exclude_result"],
        )

        self.blocking_issue = build_issue(
            category="contradiction",
            code="CONTROLLED_CONFLICT",
            blocking=True,
        )

        self.non_blocking_issue = build_issue()

    def build_report(
        self,
        decisions=None,
        issues=None,
    ):

        return ResultHandlingReport(
            validation_result=self.validation_result,
            decisions=(
                decisions
                if decisions is not None
                else [
                    self.approved_decision,
                    self.blocked_decision,
                ]
            ),
            issues=issues or [],
        )

    def test_valid_report(self):

        report = self.build_report()

        self.assertEqual(
            len(report.decisions),
            2,
        )

    def test_empty_decisions_rejected(self):

        with self.assertRaises(ValidationError):

            self.build_report(decisions=[])

    def test_duplicate_decisions_rejected(self):

        with self.assertRaises(ValidationError):

            self.build_report(
                decisions=[
                    self.approved_decision,
                    self.approved_decision,
                    self.blocked_decision,
                ],
            )

    def test_missing_decision_rejected(self):

        with self.assertRaises(ValidationError):

            self.build_report(
                decisions=[self.approved_decision],
            )

    def test_unknown_decision_identifier_rejected(self):

        unknown_decision = ResultHandlingDecision(
            result_id="unknown_result",
            validation_status="approved",
            usage_status="usable",
            actions=["use_result"],
        )

        with self.assertRaises(ValidationError):

            self.build_report(
                decisions=[
                    self.approved_decision,
                    self.blocked_decision,
                    unknown_decision,
                ],
            )

    def test_modified_validation_status_rejected(self):

        modified_decision = ResultHandlingDecision(
            result_id="result_01",
            validation_status="approved_with_warnings",
            usage_status="review_required",
            actions=["review_result"],
        )

        with self.assertRaises(ValidationError):

            self.build_report(
                decisions=[
                    modified_decision,
                    self.blocked_decision,
                ],
            )

    def test_unknown_issue_identifier_rejected(self):

        issue = build_issue(
            affected_result_ids=["unknown_result"],
        )

        with self.assertRaises(ValidationError):

            self.build_report(issues=[issue])

    def test_blocking_issue_requires_exclusion(self):

        for decision in [
            self.approved_decision,
            self.review_decision,
        ]:

            with self.subTest(
                usage_status=decision.usage_status,
            ):

                with self.assertRaises(ValidationError):

                    self.build_report(
                        decisions=[
                            decision,
                            self.blocked_decision,
                        ],
                        issues=[self.blocking_issue],
                    )

    def test_exclusion_with_blocking_issue_accepted(self):

        report = self.build_report(
            decisions=[
                self.excluded_decision,
                self.blocked_decision,
            ],
            issues=[self.blocking_issue],
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "excluded",
        )

    def test_non_blocking_issue_prevents_direct_usage(self):

        with self.assertRaises(ValidationError):

            self.build_report(
                issues=[self.non_blocking_issue],
            )

    def test_non_blocking_issue_with_review_accepted(self):

        report = self.build_report(
            decisions=[
                self.review_decision,
                self.blocked_decision,
            ],
            issues=[self.non_blocking_issue],
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "review_required",
        )

    def test_original_validation_status_preserved(self):

        report = self.build_report(
            decisions=[
                self.excluded_decision,
                self.blocked_decision,
            ],
            issues=[self.blocking_issue],
        )

        self.assertEqual(
            report.validation_result,
            self.validation_result,
        )

        self.assertEqual(
            report.validation_result.results[0].status,
            "approved",
        )

        self.assertEqual(
            report.decisions[0].usage_status,
            "excluded",
        )

    def test_multiple_affected_results_respect_blocking(self):

        issue = build_issue(
            category="contradiction",
            blocking=True,
            affected_result_ids=[
                "result_01",
                "result_02",
            ],
        )

        report = self.build_report(
            decisions=[
                self.excluded_decision,
                self.blocked_decision,
            ],
            issues=[issue],
        )

        self.assertTrue(
            all(
                decision.usage_status == "excluded"
                for decision in report.decisions
            ),
        )

    def test_json_serialization(self):

        report = self.build_report(
            decisions=[
                self.excluded_decision,
                self.blocked_decision,
            ],
            issues=[self.blocking_issue],
        )

        restored = ResultHandlingReport.model_validate_json(
            report.model_dump_json(),
        )

        self.assertEqual(restored, report)


if __name__ == "__main__":

    unittest.main()