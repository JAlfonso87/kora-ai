from copy import deepcopy
from math import isclose, isfinite
from typing import Any

from app.ai_module.agents.analysis_validation.models import (
    AnalysisValidationResult,
    ReceivedAgentResult,
    ValidatedAgentResult,
    FindingSeverity,
)

from app.ai_module.agents.analysis_validation.handling_models import (
    ResultIssue,
    IssueCategory,
    ResultComparison,
    ResultHandlingRequest,
    ResultHandlingDecision,
    ResultHandlingReport,
    ResultUsageStatus,
    HandlingAction,
    RESULT_USAGE_BY_STATUS,
    RESULT_USAGE_PRIORITY,
)


class ResultHandler:
    """Handle validation outcomes and communicate detected issues."""

    BLOCKING_CONTRADICTION_CODES: set[str] = {
        "NUTRITIONAL_CONTEXT_INCONSISTENT",
        "CANDIDATE_FOOD_NAME_CONFLICT",
        "CANDIDATE_CALORIE_CONFLICT",
        "VISION_FOOD_FACTS_CONFLICT",
    }

    NON_BLOCKING_CONTRADICTION_CODES: set[str] = {
        "BAYES_EVIDENCE_CONFLICT",
    }

    BLOCKING_EXECUTION_ERROR_CODES: set[str] = {
        "EMPTY_AGENT_RESULT",
        "INVALID_SUCCESS_INDICATOR",
        "INVALID_RESULT_STATUS",
        "AGENT_EXECUTION_ERROR",
        "UNSUCCESSFUL_AGENT_RESULT",
        "RULES_EVALUATION_ERROR",
        "INDIVIDUAL_VALIDATION_ERROR",
    }

    NON_BLOCKING_EXECUTION_ERROR_CODES: set[str] = {
        "BAYES_EXECUTION_ERROR",
        "BAYES_RESULT_INVALID",
        "BAYES_UNSUCCESSFUL_RESULT",
    }

    DEFERRED_INFORMATION_CODES: set[str] = {
        "NUTRITIONAL_CONTEXT_NONFINITE",
        "UNRECOGNIZED_AGENT_STATUS",
    }

    COMPARABLE_VALIDATION_STATUSES: set[str] = {
        "approved",
        "approved_with_warnings",
    }

    CALORIE_COMPARISON_TOLERANCE: float = 1.0

    SHARED_BLOCKING_RESTRICTION_CODES: set[str] = {
        "POSSIBLE_ALLERGEN_CONFLICT",
        "DIRECT_ALLERGEN_CONFLICT",
        "USER_AVOIDED_FOOD",
        "FOOD_UNAVAILABLE",
        "DIRECT_AVOIDED_FOOD_MATCH",
        "DIRECT_UNAVAILABLE_FOOD_MATCH",
    }

    BLOCKING_INFORMATION_CODES: set[str] = {
        "AGENT_INFORMATION_UNAVAILABLE",
        "UNCERTAIN_AGENT_RESULT",
        "INGREDIENTS_UNVERIFIED",
        "FOOD_RESTRICTIONS_UNKNOWN",
        "CANDIDATE_FOOD_FACTS_MISSING",
        "CANDIDATE_FOOD_NAME_MISSING",
        "FOOD_INGREDIENTS_UNVERIFIED",
        "FOOD_ALLERGENS_UNKNOWN",
        "KNOWLEDGE_ANSWER_MISSING",
        "KNOWLEDGE_SOURCES_MISSING",
        "INVALID_VISION_CONTENT",
        "VISION_PREDICTIONS_MISSING",
        "INVALID_VISION_PREDICTIONS",
        "CANDIDATE_CONTENT_MISSING",
        "INVALID_REPORTED_CALORIES",
        "CANDIDATE_CALORIE_FACT_MISSING",
        "UNSUPPORTED_RESULT_CONTENT",
        "NUTRITIONAL_CONTEXT_NONFINITE",
        "UNRECOGNIZED_AGENT_STATUS",
    }

    RETRY_EVALUATION_CODES: set[str] = {
        "AGENT_EXECUTION_ERROR",
        "RULES_EVALUATION_ERROR",
        "INDIVIDUAL_VALIDATION_ERROR",
        "BAYES_EXECUTION_ERROR",
        "BAYES_UNSUCCESSFUL_RESULT",
    }

    ALTERNATIVE_REQUIRED_CODES: set[str] = {
        "POSSIBLE_ALLERGEN_CONFLICT",
        "DIRECT_ALLERGEN_CONFLICT",
        "USER_AVOIDED_FOOD",
        "FOOD_UNAVAILABLE",
        "DIRECT_AVOIDED_FOOD_MATCH",
        "DIRECT_UNAVAILABLE_FOOD_MATCH",
        "CROSS_RESULT_BLOCKING_RESTRICTION",
    }

    ACTION_PRIORITY: tuple[HandlingAction, ...] = (
        "exclude_result",
        "resolve_conflict",
        "request_information",
        "find_alternative",
        "retry_evaluation",
        "review_result",
        "use_result",
    )

    def _collect_non_compliance_issues(
        self,
        validated_result: ValidatedAgentResult,
    ) -> list[ResultIssue]:
        """Convert nutritional violations and restrictions into issues."""

        issues: list[ResultIssue] = []

        result_id = validated_result.result_id

        restrictions_by_key = {
            (
                restriction.code,
                restriction.source,
            ): restriction
            for restriction in validated_result.restrictions
        }

        processed_restrictions = set()

        # 1. Process critical and constraint findings.

        for finding in validated_result.findings:

            if finding.severity not in {
                "critical",
                "constraint",
            }:
                continue

            key = (
                finding.code,
                finding.source,
            )

            associated_restriction = (
                restrictions_by_key.get(key)
            )

            blocking = (
                finding.severity == "critical"
                or (
                    associated_restriction is not None
                    and associated_restriction.blocking
                )
            )

            category: IssueCategory = "non_compliance"

            if (
                finding.source == "bayes"
                and finding.code
                == "BAYES_NEGATIVE_RECOMMENDATION"
                and not blocking
            ):
                category = "warning"

            metadata = {
                "criterion": finding.criterion,
                "finding_metadata": deepcopy(
                    finding.metadata,
                ),
            }

            if associated_restriction is not None:

                metadata["restriction_message"] = (
                    associated_restriction.message
                )

                processed_restrictions.add(key)

            issues.append(
                ResultIssue(
                    category=category,
                    severity=finding.severity,
                    code=finding.code,
                    message=finding.message,
                    source=finding.source,
                    affected_result_ids=[result_id],
                    blocking=blocking,
                    metadata=metadata,
                )
            )

        # 2. Process restrictions without associated findings.

        for restriction in validated_result.restrictions:

            key = (
                restriction.code,
                restriction.source,
            )

            if key in processed_restrictions:
                continue

            severity: FindingSeverity = "constraint"

            category: IssueCategory = "non_compliance"

            if (
                restriction.source == "bayes"
                and restriction.code
                == "BAYES_NEGATIVE_RECOMMENDATION"
                and not restriction.blocking
            ):
                category = "warning"

            issues.append(
                ResultIssue(
                    category=category,
                    severity=severity,
                    code=restriction.code,
                    message=restriction.message,
                    source=restriction.source,
                    affected_result_ids=[result_id],
                    blocking=restriction.blocking,
                    metadata={
                        "origin": "restriction",
                    },
                )
            )

        return issues

    def _classify_warning_issue(self, code: str) -> tuple[IssueCategory, bool]:
        """Classify warning findings by category and blocking status."""

        if code in self.BLOCKING_CONTRADICTION_CODES:
            return "contradiction", True

        if code in self.NON_BLOCKING_CONTRADICTION_CODES:
            return "contradiction", False

        if code in self.BLOCKING_EXECUTION_ERROR_CODES:
            return "execution_error", True

        if code in self.NON_BLOCKING_EXECUTION_ERROR_CODES:
            return "execution_error", False

        return "warning", False

    def _collect_warning_issues(self, validated_result: ValidatedAgentResult) -> list[ResultIssue]:
        """Convert warnings, contradictions and errors into issues."""

        issues: list[ResultIssue] = []

        result_id = validated_result.result_id

        for finding in validated_result.findings:

            if finding.severity != "warning":
                continue

            if finding.code in self.DEFERRED_INFORMATION_CODES:
                continue

            category, blocking = (
                self._classify_warning_issue(
                    finding.code,
                )
            )

            issues.append(
                ResultIssue(
                    category=category,
                    severity=finding.severity,
                    code=finding.code,
                    message=finding.message,
                    source=finding.source,
                    affected_result_ids=[result_id],
                    blocking=blocking,
                    metadata={
                        "criterion": finding.criterion,
                        "finding_metadata": deepcopy(
                            finding.metadata,
                        ),
                    },
                )
            )

        return issues

    def _get_normalized_food_name(self, received_result: ReceivedAgentResult) -> str | None:
        """Return the normalized structured food name."""

        food_facts = received_result.food_facts

        if food_facts is None or food_facts.name is None:
            return None

        return food_facts.name.strip().casefold()


    def _get_single_vision_identification(
        self,
        received_result: ReceivedAgentResult,
    ) -> str | None:
        """Extract an unambiguous single vision identification."""

        if received_result.source_agent.casefold() != "vision":
            return None

        payload = received_result.payload

        if (
            payload.get("success") is not True
            or payload.get("status") != "identified"
        ):
            return None

        predictions = payload.get("predictions")

        if not isinstance(predictions, list) or not predictions:
            return None

        identified_foods: set[str] = set()

        for prediction in predictions:

            if not isinstance(prediction, dict):
                return None

            food = prediction.get("food")

            if not isinstance(food, str) or not food.strip():
                return None

            identified_foods.add(
                food.strip().casefold()
            )

        if len(identified_foods) != 1:
            return None

        return next(iter(identified_foods))


    def _get_shared_blocking_restrictions(
        self,
        validated_result: ValidatedAgentResult,
    ) -> set[str]:
        """Extract confirmed deterministic blocking conditions."""

        blocking_codes = {
            restriction.code
            for restriction in validated_result.restrictions
            if restriction.blocking
            and restriction.source in {
                "rules",
                "direct_validation",
            }
            and restriction.code
            in self.SHARED_BLOCKING_RESTRICTION_CODES
        }

        blocking_codes.update(
            finding.code
            for finding in validated_result.findings
            if finding.severity == "critical"
            and finding.source in {
                "rules",
                "direct_validation",
            }
            and finding.code
            in self.SHARED_BLOCKING_RESTRICTION_CODES
        )

        return blocking_codes

    def _build_comparison_issue(self, comparison: ResultComparison, category: IssueCategory, severity: FindingSeverity, code: str, message: str, blocking: bool, details: dict[str, Any] | None = None) -> ResultIssue:
        """Build a structured issue for related results."""

        return ResultIssue(
            category=category,
            severity=severity,
            code=code,
            message=message,
            source="direct_validation",
            affected_result_ids=sorted([
                comparison.first_result_id,
                comparison.second_result_id,
            ]),
            blocking=blocking,
            metadata={
                "criterion": "CV06",
                "comparison_type": comparison.comparison_type,
                "scope_id": comparison.scope_id,
                "details": deepcopy(details or {}),
            },
        )


    def _build_incomplete_comparison_issue(self, comparison: ResultComparison, reason: str) -> ResultIssue:
        """Report that a requested comparison cannot be completed."""

        return self._build_comparison_issue(
            comparison=comparison,
            category="insufficient_information",
            severity="missing_information",
            code="COMPARISON_INFORMATION_UNAVAILABLE",
            message=(
                "The related results could not be "
                "compared reliably."
            ),
            blocking=False,
            details={
                "reason": reason,
            },
        )

    def _compare_food_calories(self, comparison: ResultComparison, first_result: ReceivedAgentResult, second_result: ReceivedAgentResult) -> ResultIssue | None:
        """Compare calorie values for the same declared food portion."""

        first_name = self._get_normalized_food_name(
            first_result,
        )

        second_name = self._get_normalized_food_name(
            second_result,
        )

        if (
            first_name is None
            or second_name is None
            or first_name != second_name
        ):
            return self._build_incomplete_comparison_issue(
                comparison,
                "Matching structured food identities are required.",
            )

        first_calories = first_result.food_facts.calories_kcal
        second_calories = second_result.food_facts.calories_kcal

        if (
            first_calories is None
            or second_calories is None
            or not isfinite(first_calories)
            or not isfinite(second_calories)
        ):
            return self._build_incomplete_comparison_issue(
                comparison,
                "Comparable finite calorie values are required.",
            )

        if isclose(
            first_calories,
            second_calories,
            rel_tol=0.0,
            abs_tol=self.CALORIE_COMPARISON_TOLERANCE,
        ):
            return None

        return self._build_comparison_issue(
            comparison=comparison,
            category="contradiction",
            severity="warning",
            code="CROSS_RESULT_CALORIE_CONFLICT",
            message=(
                "Related results report incompatible "
                "calorie values for the same food portion."
            ),
            blocking=True,
            details={
                "food_name": first_name,
                "calories_by_result": {
                    first_result.result_id: first_calories,
                    second_result.result_id: second_calories,
                },
                "difference_kcal": abs(
                    first_calories - second_calories
                ),
                "tolerance_kcal": (
                    self.CALORIE_COMPARISON_TOLERANCE
                ),
            },
        )

    def _compare_vision_identifications(self, comparison: ResultComparison, first_result: ReceivedAgentResult, second_result: ReceivedAgentResult) -> ResultIssue | None:
        """Compare single identifications of the same visual entity."""

        first_food = self._get_single_vision_identification(
            first_result,
        )

        second_food = self._get_single_vision_identification(
            second_result,
        )

        if first_food is None or second_food is None:
            return self._build_incomplete_comparison_issue(
                comparison,
                "Single comparable vision identifications are required.",
            )

        if first_food == second_food:
            return None

        return self._build_comparison_issue(
            comparison=comparison,
            category="contradiction",
            severity="warning",
            code="CROSS_RESULT_VISION_CONFLICT",
            message=(
                "Related vision results report different "
                "identifications for the same visual entity."
            ),
            blocking=True,
            details={
                "identifications_by_result": {
                    first_result.result_id: first_food,
                    second_result.result_id: second_food,
                },
            },
        )

    def _compare_candidate_restrictions(self, comparison: ResultComparison, first_result: ReceivedAgentResult, second_result: ReceivedAgentResult, first_validated: ValidatedAgentResult, second_validated: ValidatedAgentResult) -> ResultIssue | None:
        """Preserve blocking restrictions across shared candidates."""

        first_name = self._get_normalized_food_name(
            first_result,
        )

        second_name = self._get_normalized_food_name(
            second_result,
        )

        if (
            first_name is None
            or second_name is None
            or first_name != second_name
        ):
            return self._build_incomplete_comparison_issue(
                comparison,
                "Matching candidate food identities are required.",
            )

        first_blocks = self._get_shared_blocking_restrictions(
            first_validated,
        )

        second_blocks = self._get_shared_blocking_restrictions(
            second_validated,
        )

        first_comparable = (
            first_validated.status
            in self.COMPARABLE_VALIDATION_STATUSES
        )

        second_comparable = (
            second_validated.status
            in self.COMPARABLE_VALIDATION_STATUSES
        )

        shared_restriction_conflict = (
            (
                bool(first_blocks)
                and second_comparable
            )
            or (
                bool(second_blocks)
                and first_comparable
            )
        )

        if shared_restriction_conflict:

            return self._build_comparison_issue(
                comparison=comparison,
                category="non_compliance",
                severity="constraint",
                code="CROSS_RESULT_BLOCKING_RESTRICTION",
                message=(
                    "A blocking restriction was identified "
                    "for the shared candidate. Related results "
                    "must not be used until it is resolved."
                ),
                blocking=True,
                details={
                    "candidate_food": first_name,
                    "blocking_codes_by_result": {
                        first_result.result_id: sorted(first_blocks),
                        second_result.result_id: sorted(second_blocks),
                    },
                },
            )

        if first_comparable and second_comparable:
            return None

        if (
            first_validated.status == "blocked"
            and second_validated.status == "blocked"
            and first_blocks
            and second_blocks
        ):
            return None

        return self._build_incomplete_comparison_issue(
            comparison,
            "The shared restriction evaluation is incomplete.",
        )

    def _collect_cross_result_issues(self, request: ResultHandlingRequest, validation_result: AnalysisValidationResult) -> list[ResultIssue]:
        """Evaluate explicitly related agent results."""

        issues: list[ResultIssue] = []

        received_results = {
            result.result_id: result
            for result in request.validation_request.results
        }

        validated_results = {
            result.result_id: result
            for result in validation_result.results
        }

        if (
            request.validation_request.query
            != validation_result.query
            or set(received_results) != set(validated_results)
        ):
            raise ValueError(
                "Received and validated results do not match."
            )

        for result_id, received in received_results.items():

            if (
                received.source_agent
                != validated_results[result_id].source_agent
            ):
                raise ValueError(
                    "Result source identifiers do not match."
                )

        for comparison in request.comparisons:

            first_result = received_results[
                comparison.first_result_id
            ]

            second_result = received_results[
                comparison.second_result_id
            ]

            first_validated = validated_results[
                comparison.first_result_id
            ]

            second_validated = validated_results[
                comparison.second_result_id
            ]

            if comparison.comparison_type == (
                "same_candidate_restrictions"
            ):
                issue = self._compare_candidate_restrictions(
                    comparison,
                    first_result,
                    second_result,
                    first_validated,
                    second_validated,
                )

            elif (
                first_validated.status
                not in self.COMPARABLE_VALIDATION_STATUSES
                or second_validated.status
                not in self.COMPARABLE_VALIDATION_STATUSES
            ):
                issue = self._build_incomplete_comparison_issue(
                    comparison,
                    "Both results require valid comparable content.",
                )

            elif comparison.comparison_type == (
                "same_food_calories"
            ):
                issue = self._compare_food_calories(
                    comparison,
                    first_result,
                    second_result,
                )

            elif comparison.comparison_type == (
                "same_image_identification"
            ):
                issue = self._compare_vision_identifications(
                    comparison,
                    first_result,
                    second_result,
                )

            else:
                raise ValueError(
                    "Unsupported result comparison type."
                )

            if issue is not None:
                issues.append(issue)

        return issues

    def _collect_information_findings(self, validated_result: ValidatedAgentResult) -> list[ResultIssue]:
        """Convert insufficient information findings into issues."""

        issues: list[ResultIssue] = []

        result_id = validated_result.result_id

        for finding in validated_result.findings:

            is_information_finding = (
                finding.severity == "missing_information"
            )

            is_deferred_information = (
                finding.severity == "warning"
                and finding.code in self.DEFERRED_INFORMATION_CODES
            )

            if not (
                is_information_finding
                or is_deferred_information
            ):
                continue

            blocking = (
                finding.code in self.BLOCKING_INFORMATION_CODES
            )

            issues.append(
                ResultIssue(
                    category="insufficient_information",
                    severity=finding.severity,
                    code=finding.code,
                    message=finding.message,
                    source=finding.source,
                    affected_result_ids=[result_id],
                    blocking=blocking,
                    metadata={
                        "criterion": finding.criterion,
                        "finding_metadata": deepcopy(
                            finding.metadata,
                        ),
                        "origin": "finding",
                    },
                )
            )

        return issues

    def _collect_missing_information_issues(self, validated_result: ValidatedAgentResult) -> list[ResultIssue]:
        """Communicate missing facts and their usage implications."""

        issues: list[ResultIssue] = []

        result_id = validated_result.result_id

        for information in validated_result.missing_information:

            code = (
                "REQUIRED_INFORMATION_MISSING"
                if information.required
                else "OPTIONAL_INFORMATION_MISSING"
            )

            message = (
                f"Required information is missing: "
                f"'{information.fact}'."
                if information.required
                else (
                    f"Additional information is unavailable: "
                    f"'{information.fact}'."
                )
            )

            issues.append(
                ResultIssue(
                    category="insufficient_information",
                    severity="missing_information",
                    code=code,
                    message=message,
                    source="direct_validation",
                    affected_result_ids=[result_id],
                    blocking=information.required,
                    metadata={
                        "fact": information.fact,
                        "reason": information.reason,
                        "required": information.required,
                        "origin": "missing_information",
                    },
                )
            )

        return issues

    def _collect_insufficient_information_issues(self, validated_result: ValidatedAgentResult) -> list[ResultIssue]:
        """Collect all insufficient information conditions."""

        finding_issues = self._collect_information_findings(
            validated_result,
        )

        missing_information_issues = (
            self._collect_missing_information_issues(
                validated_result,
            )
        )

        return [
            *finding_issues,
            *missing_information_issues,
        ]

    def _collect_status_issues(self, validated_result: ValidatedAgentResult, existing_issues: list[ResultIssue]) -> list[ResultIssue]:
        """Report validation statuses not represented by existing issues."""

        result_id = validated_result.result_id
        status = validated_result.status

        related_issues = [
            issue
            for issue in existing_issues
            if result_id in issue.affected_result_ids
        ]

        if status == "approved":
            return []

        category: IssueCategory
        severity: FindingSeverity
        blocking: bool

        if status == "approved_with_warnings":

            if related_issues:
                return []

            category = "warning"
            severity = "warning"
            blocking = False
            code = "VALIDATION_STATUS_WARNING"

            message = (
                "The validation result requires review."
            )

        elif status == "insufficient_information":

            if any(
                issue.blocking
                and issue.category in {
                    "insufficient_information",
                    "contradiction",
                }
                for issue in related_issues
            ):
                return []

            category = "insufficient_information"
            severity = "missing_information"
            blocking = True
            code = "VALIDATION_STATUS_INSUFFICIENT"

            message = (
                "Additional or corrected information "
                "is required before using the result."
            )

        elif status == "blocked":

            if any(
                issue.blocking
                and issue.category == "non_compliance"
                for issue in related_issues
            ):
                return []

            category = "non_compliance"
            severity = "constraint"
            blocking = True
            code = "VALIDATION_STATUS_BLOCKED"

            message = (
                "The original validation status prevents "
                "the result from being used."
            )

        elif status == "error":

            if any(
                issue.blocking
                and issue.category == "execution_error"
                for issue in related_issues
            ):
                return []

            category = "execution_error"
            severity = "warning"
            blocking = True
            code = "VALIDATION_STATUS_ERROR"

            message = (
                "The validation workflow could not "
                "be completed successfully."
            )

        else:
            raise ValueError(
                "Unsupported validation status."
            )

        return [
            ResultIssue(
                category=category,
                severity=severity,
                code=code,
                message=message,
                source="direct_validation",
                affected_result_ids=[result_id],
                blocking=blocking,
                metadata={
                    "origin": "validation_status",
                    "validation_status": status,
                },
            )
        ]

    def _determine_usage_status(self, validated_result: ValidatedAgentResult, issues: list[ResultIssue]) -> ResultUsageStatus:
        """Determine result usability without weakening validation."""

        usage_status = RESULT_USAGE_BY_STATUS[
            validated_result.status
        ]

        for issue in issues:

            if (
                validated_result.result_id
                not in issue.affected_result_ids
            ):
                continue

            issue_usage_status: ResultUsageStatus = (
                "excluded"
                if issue.blocking
                else "review_required"
            )

            if (
                RESULT_USAGE_PRIORITY[issue_usage_status]
                > RESULT_USAGE_PRIORITY[usage_status]
            ):
                usage_status = issue_usage_status

        return usage_status

    def _determine_handling_actions(self, validated_result: ValidatedAgentResult, usage_status: ResultUsageStatus, issues: list[ResultIssue]) -> list[HandlingAction]:
        """Determine corrective actions for the affected result."""

        if usage_status == "usable":
            return ["use_result"]

        actions: set[HandlingAction] = set()

        if usage_status == "excluded":
            actions.add("exclude_result")

        elif usage_status == "review_required":
            actions.add("review_result")

        for issue in issues:

            if (
                validated_result.result_id
                not in issue.affected_result_ids
            ):
                continue

            if issue.category == "non_compliance":

                if issue.code in self.ALTERNATIVE_REQUIRED_CODES:
                    actions.add("find_alternative")

                else:
                    actions.add("review_result")

            elif issue.category == "contradiction":
                actions.add("resolve_conflict")

            elif issue.category == "insufficient_information":
                actions.add("request_information")

            elif issue.category == "execution_error":

                actions.add("review_result")

                if issue.code in self.RETRY_EVALUATION_CODES:
                    actions.add("retry_evaluation")

            elif issue.category == "warning":
                actions.add("review_result")

        if validated_result.status == "insufficient_information":
            actions.add("request_information")

        if validated_result.status == "error":
            actions.add("review_result")

        return [
            action
            for action in self.ACTION_PRIORITY
            if action in actions
        ]

    def _build_handling_decision(self, validated_result: ValidatedAgentResult, issues: list[ResultIssue]) -> ResultHandlingDecision:
        """Build the operational decision for an individual result."""

        usage_status = self._determine_usage_status(
            validated_result,
            issues,
        )

        actions = self._determine_handling_actions(
            validated_result,
            usage_status,
            issues,
        )

        return ResultHandlingDecision(
            result_id=validated_result.result_id,
            validation_status=validated_result.status,
            usage_status=usage_status,
            actions=actions,
        )

    def _collect_individual_issues(self, validated_result: ValidatedAgentResult) -> list[ResultIssue]:
        """Collect all issues associated with an individual result."""

        issues: list[ResultIssue] = []

        issues.extend(
            self._collect_non_compliance_issues(
                validated_result,
            )
        )

        issues.extend(
            self._collect_warning_issues(
                validated_result,
            )
        )

        issues.extend(
            self._collect_insufficient_information_issues(
                validated_result,
            )
        )

        issues.extend(
            self._collect_status_issues(
                validated_result,
                issues,
            )
        )

        return issues

    def _consolidate_issues(self, issues: list[ResultIssue]) -> list[ResultIssue]:
        """Remove equivalent issues while preserving distinct records."""

        consolidated_issues: list[ResultIssue] = []

        for issue in issues:

            normalized_issue = issue.model_copy(
                deep=True,
                update={
                    "affected_result_ids": sorted(
                        issue.affected_result_ids,
                    ),
                },
            )

            if normalized_issue not in consolidated_issues:

                consolidated_issues.append(
                    normalized_issue,
                )

        return consolidated_issues

    def handle(self, request: ResultHandlingRequest, validation_result: AnalysisValidationResult) -> ResultHandlingReport:
        """Generate a structured report for validated agent results."""

        # 1. Validate correspondence and evaluate related results.

        cross_result_issues = (
            self._collect_cross_result_issues(
                request,
                validation_result,
            )
        )

        # 2. Collect individual validation issues.

        issues: list[ResultIssue] = []

        for validated_result in validation_result.results:

            issues.extend(
                self._collect_individual_issues(
                    validated_result,
                )
            )

        # 3. Incorporate cross-result issues.

        issues.extend(
            cross_result_issues,
        )

        # 4. Consolidate equivalent issues.

        consolidated_issues = self._consolidate_issues(
            issues,
        )

        # 5. Build individual handling decisions.

        decisions: list[ResultHandlingDecision] = [
            self._build_handling_decision(
                validated_result,
                consolidated_issues,
            )
            for validated_result in validation_result.results
        ]

        # 6. Generate the structured report.

        return ResultHandlingReport(
            validation_result=validation_result.model_copy(
                deep=True,
            ),
            decisions=decisions,
            issues=consolidated_issues,
        )