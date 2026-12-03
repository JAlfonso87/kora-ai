from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.ai_module.agents.analysis_validation.models import (
    AnalysisValidationRequest,
    AnalysisValidationResult,
    NonEmptyString,
    ValidationStatus,
    FindingSeverity,
    FindingSource,
)


# RESULT HANDLING TYPES


ResultUsageStatus = Literal[
    "usable",
    "review_required",
    "excluded",
]


IssueCategory = Literal[
    "non_compliance",
    "contradiction",
    "insufficient_information",
    "warning",
    "execution_error",
]


HandlingAction = Literal[
    "use_result",
    "review_result",
    "request_information",
    "resolve_conflict",
    "exclude_result",
    "retry_evaluation",
    "find_alternative",
]


ComparisonType = Literal[
    "same_food_calories",
    "same_image_identification",
    "same_candidate_restrictions",
]


# RESULT USAGE CLASSIFICATION


RESULT_USAGE_BY_STATUS: dict[
    ValidationStatus,
    ResultUsageStatus,
] = {
    "approved": "usable",
    "approved_with_warnings": "review_required",
    "insufficient_information": "excluded",
    "blocked": "excluded",
    "error": "excluded",
}


RESULT_USAGE_PRIORITY: dict[ResultUsageStatus, int] = {
    "usable": 0,
    "review_required": 1,
    "excluded": 2,
}


# RESULT COMPARISON CONTRACT


class ResultComparison(BaseModel):
    """Define an explicit comparison between related results."""

    model_config = ConfigDict(extra="forbid")

    first_result_id: NonEmptyString

    second_result_id: NonEmptyString

    comparison_type: ComparisonType

    scope_id: NonEmptyString

    @model_validator(mode="after")
    def validate_result_identifiers(self):

        if self.first_result_id == self.second_result_id:
            raise ValueError(
                "A result cannot be compared with itself."
            )

        return self


# RESULT HANDLING INPUT


class ResultHandlingRequest(BaseModel):
    """Represent the input required for result handling."""

    model_config = ConfigDict(extra="forbid")

    validation_request: AnalysisValidationRequest

    comparisons: list[ResultComparison] = Field(
        default_factory=list,
    )

    @model_validator(mode="after")
    def validate_comparisons(self):

        result_ids = {
            result.result_id
            for result in self.validation_request.results
        }

        comparison_keys = set()

        for comparison in self.comparisons:

            if (
                comparison.first_result_id not in result_ids
                or comparison.second_result_id not in result_ids
            ):
                raise ValueError(
                    "Comparison references an unknown result."
                )

            compared_ids = tuple(sorted([
                comparison.first_result_id,
                comparison.second_result_id,
            ]))

            key = (
                compared_ids,
                comparison.comparison_type,
            )

            if key in comparison_keys:
                raise ValueError(
                    "Duplicate result comparison."
                )

            comparison_keys.add(key)

        return self


# STRUCTURED ISSUE CONTRACT


class ResultIssue(BaseModel):
    """Represent an issue affecting one or more results."""

    model_config = ConfigDict(extra="forbid")

    category: IssueCategory

    severity: FindingSeverity

    code: NonEmptyString

    message: NonEmptyString

    source: FindingSource

    affected_result_ids: list[NonEmptyString] = Field(
        min_length=1,
    )

    blocking: bool

    metadata: dict[str, Any] = Field(
        default_factory=dict,
    )

    @model_validator(mode="after")
    def validate_issue(self):

        if len(self.affected_result_ids) != len(
            set(self.affected_result_ids)
        ):
            raise ValueError(
                "Affected result identifiers must be unique."
            )

        if self.severity == "critical" and not self.blocking:
            raise ValueError(
                "Critical issues must be blocking."
            )

        return self


# INDIVIDUAL HANDLING DECISION


class ResultHandlingDecision(BaseModel):
    """Define how an individual result may be used."""

    model_config = ConfigDict(extra="forbid")

    result_id: NonEmptyString

    validation_status: ValidationStatus

    usage_status: ResultUsageStatus

    actions: list[HandlingAction] = Field(
        min_length=1,
    )

    @model_validator(mode="after")
    def validate_handling_decision(self):

        minimum_usage_status = RESULT_USAGE_BY_STATUS[
            self.validation_status
        ]

        if (
            RESULT_USAGE_PRIORITY[self.usage_status]
            < RESULT_USAGE_PRIORITY[minimum_usage_status]
        ):
            raise ValueError(
                "Result handling cannot weaken "
                "the original validation status."
            )

        if len(self.actions) != len(set(self.actions)):
            raise ValueError(
                "Handling actions must be unique."
            )

        required_action: dict[
            ResultUsageStatus,
            HandlingAction,
        ] = {
            "usable": "use_result",
            "review_required": "review_result",
            "excluded": "exclude_result",
        }

        if required_action[self.usage_status] not in self.actions:
            raise ValueError(
                "The required handling action is missing."
            )

        if self.usage_status == "usable":

            if self.actions != ["use_result"]:
                raise ValueError(
                    "Usable results cannot contain "
                    "pending corrective actions."
                )

        elif "use_result" in self.actions:
            raise ValueError(
                "Non-usable results cannot be used directly."
            )

        if (
            self.usage_status != "excluded"
            and "exclude_result" in self.actions
        ):
            raise ValueError(
                "Exclusion requires an excluded usage status."
            )

        return self


# STRUCTURED RESULT HANDLING REPORT


class ResultHandlingReport(BaseModel):
    """Communicate validation outcomes and corrective actions."""

    model_config = ConfigDict(extra="forbid")

    validation_result: AnalysisValidationResult

    decisions: list[ResultHandlingDecision] = Field(
        min_length=1,
    )

    issues: list[ResultIssue] = Field(
        default_factory=list,
    )

    @model_validator(mode="after")
    def validate_report(self):

        validated_results = {
            result.result_id: result
            for result in self.validation_result.results
        }

        decisions = {
            decision.result_id: decision
            for decision in self.decisions
        }

        if len(decisions) != len(self.decisions):
            raise ValueError(
                "Duplicate result handling decisions."
            )

        if set(validated_results) != set(decisions):
            raise ValueError(
                "Every validated result must have "
                "exactly one handling decision."
            )

        for result_id, decision in decisions.items():

            if (
                decision.validation_status
                != validated_results[result_id].status
            ):
                raise ValueError(
                    "Handling decision does not match "
                    "the original validation status."
                )

        for issue in self.issues:

            for result_id in issue.affected_result_ids:

                if result_id not in decisions:
                    raise ValueError(
                        "Issue references an unknown result."
                    )

                usage_status = decisions[
                    result_id
                ].usage_status

                if issue.blocking and usage_status != "excluded":
                    raise ValueError(
                        "Results affected by blocking "
                        "issues must be excluded."
                    )

                if usage_status == "usable":
                    raise ValueError(
                        "Results with unresolved issues "
                        "cannot be used directly."
                    )

        return self