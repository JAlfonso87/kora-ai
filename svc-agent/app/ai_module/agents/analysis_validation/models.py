from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.context_module.nutritional_profile.models import (
    NutritionalContext,
)

from app.toolbox_module.general_tools.models.input_models_general import (
    BayesReasoningRequirements,
    EvaluationResult,
)


NonEmptyString = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
    ),
]


ValidationCriterion = Literal[
    "CV01",
    "CV02",
    "CV03",
    "CV04",
    "CV05",
    "CV06",
    "CV07",
]


FindingSeverity = Literal[
    "critical",
    "constraint",
    "warning",
    "missing_information",
    "informational",
]


FindingSource = Literal[
    "rules",
    "bayes",
    "direct_validation",
]


ValidationStatus = Literal[
    "approved",
    "approved_with_warnings",
    "insufficient_information",
    "blocked",
    "error",
]

class CandidateFoodFacts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonEmptyString | None = None

    ingredients: list[NonEmptyString] | None = None

    allergens: list[NonEmptyString] | None = None

    calories_kcal: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )

    data_source: NonEmptyString | None = None

class ReceivedAgentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    result_id: NonEmptyString

    source_agent: NonEmptyString

    payload: dict[str, Any]

    food_facts: CandidateFoodFacts | None = None

    bayes_requests: list[BayesReasoningRequirements] = Field(
        default_factory=list,
    )

class AnalysisValidationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: NonEmptyString

    nutritional_context: NutritionalContext | None

    results: list[ReceivedAgentResult] = Field(
        min_length=1,
    )

    @model_validator(mode="after")
    def validate_unique_result_ids(self):
        result_ids = [
            result.result_id
            for result in self.results
        ]

        if len(result_ids) != len(set(result_ids)):
            raise ValueError(
                "Result identifiers must be unique "
                "within the validation request."
            )

        return self

class ValidationFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    criterion: ValidationCriterion

    severity: FindingSeverity

    code: NonEmptyString

    message: NonEmptyString

    source: FindingSource

    affected_result_id: NonEmptyString

    metadata: dict[str, Any] = Field(
        default_factory=dict,
    )

class ValidationRestriction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: NonEmptyString

    message: NonEmptyString

    source: FindingSource

    affected_result_id: NonEmptyString

    blocking: bool

class ValidationObservation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: NonEmptyString

    message: NonEmptyString

    source: FindingSource

    affected_result_id: NonEmptyString

class MissingInformation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fact: NonEmptyString

    reason: NonEmptyString

    affected_result_id: NonEmptyString

    required: bool

class ValidatedAgentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    result_id: NonEmptyString

    source_agent: NonEmptyString

    status: ValidationStatus

    summary: NonEmptyString

    evaluated_criteria: list[ValidationCriterion] = Field(
        default_factory=list,
    )

    findings: list[ValidationFinding] = Field(
        default_factory=list,
    )

    restrictions: list[ValidationRestriction] = Field(
        default_factory=list,
    )

    observations: list[ValidationObservation] = Field(
        default_factory=list,
    )

    missing_information: list[MissingInformation] = Field(
        default_factory=list,
    )

    rules_result: EvaluationResult | None = None

    bayes_results: list[dict[str, Any]] = Field(
        default_factory=list,
    )

    @model_validator(mode="after")
    def validate_result_consistency(self):
        related_items = [
            *self.findings,
            *self.restrictions,
            *self.observations,
            *self.missing_information,
        ]

        for item in related_items:
            if item.affected_result_id != self.result_id:
                raise ValueError(
                    "All validation items must reference "
                    "the evaluated result."
                )

        has_blocking_restrictions = any(
            restriction.blocking
            for restriction in self.restrictions
        )

        has_critical_findings = any(
            finding.severity == "critical"
            for finding in self.findings
        )

        has_bayes_safety_block = any(
            result.get("safety_block") is True
            for result in self.bayes_results
        )

        if (
            has_blocking_restrictions
            or has_critical_findings
            or has_bayes_safety_block
        ) and self.status != "blocked":
            raise ValueError(
                "Results with critical findings or blocking "
                "restrictions must have blocked status."
            )

        has_required_missing_information = any(
            information.required
            for information in self.missing_information
        )

        if (
            has_required_missing_information
            and self.status in {
                "approved",
                "approved_with_warnings",
            }
        ):
            raise ValueError(
                "Results with required missing information "
                "cannot be approved."
            )

        has_warnings = any(
            finding.severity in {"warning", "constraint"}
            for finding in self.findings
        )

        if (
            has_warnings or self.restrictions
        ) and self.status == "approved":
            raise ValueError(
                "Results with warnings or restrictions "
                "cannot be unconditionally approved."
            )

        return self

def derive_overall_status(
    results: list[ValidatedAgentResult],
) -> ValidationStatus:
    if not results:
        raise ValueError(
            "At least one validation result is required."
        )

    statuses = {
        result.status
        for result in results
    }

    if statuses == {"approved"}:
        return "approved"

    if statuses.intersection({
        "approved",
        "approved_with_warnings",
    }):
        return "approved_with_warnings"

    if "error" in statuses:
        return "error"

    if "insufficient_information" in statuses:
        return "insufficient_information"

    return "blocked"

class AnalysisValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ValidationStatus

    query: NonEmptyString

    summary: NonEmptyString

    results: list[ValidatedAgentResult] = Field(
        min_length=1,
    )

    @model_validator(mode="after")
    def validate_output_consistency(self):
        result_ids = [
            result.result_id
            for result in self.results
        ]

        if len(result_ids) != len(set(result_ids)):
            raise ValueError(
                "Result identifiers must be unique "
                "within the validation response."
            )

        expected_status = derive_overall_status(
            self.results,
        )

        if self.status != expected_status:
            raise ValueError(
                f"Inconsistent overall validation status. "
                f"Expected '{expected_status}', "
                f"received '{self.status}'."
            )

        return self