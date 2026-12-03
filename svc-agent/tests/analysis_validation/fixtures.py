from copy import deepcopy
from typing import Any

from app.context_module.nutritional_profile.models import (
    NutritionalContext,
)

from app.ai_module.agents.analysis_validation.models import (
    ReceivedAgentResult,
    AnalysisValidationRequest,
    AnalysisValidationResult,
    ValidatedAgentResult,
    ValidationStatus,
    FindingSeverity,
    FindingSource,
    derive_overall_status,
)

from app.ai_module.agents.analysis_validation.handling_models import (
    ResultComparison,
    ResultHandlingRequest,
    ResultIssue,
    ComparisonType,
    IssueCategory,
)


# DEFAULT TEST DATA


DEFAULT_QUERY = "Evaluate nutritional information."

DEFAULT_SESSION_ID = "analysis_validation_test"

DEFAULT_NUTRITIONAL_CONTEXT: dict[str, Any] = {
    "goals": {
        "primary_goal": "maintenance",
        "calorie_target_kcal": 2000,
        "protein_target_g": 120,
        "fats_target_g": 60,
        "carbohydrates_target_g": 245,
    },
    "current_consumption": {
        "calories_kcal": 500,
        "protein_g": 30,
        "fats_g": 15,
        "carbohydrates_g": 60,
    },
    "remaining_nutrients": {
        "calories_kcal": 1500,
        "protein_g": 90,
        "fats_g": 45,
        "carbohydrates_g": 185,
    },
    "food_preferences": {
        "preferred_foods": ["Oatmeal"],
    },
    "food_restrictions": {
        "allergies": ["Milk"],
        "avoided_foods": [],
        "unavailable_foods": [],
    },
}


# INTERNAL UTILITIES


def _merge_data(
    base: dict[str, Any],
    overrides: dict[str, Any],
) -> dict[str, Any]:
    """Merge nested test data without modifying original objects."""

    result = deepcopy(base)

    for key, value in overrides.items():

        if (
            isinstance(value, dict)
            and isinstance(result.get(key), dict)
        ):
            result[key] = _merge_data(
                result[key],
                value,
            )

        else:
            result[key] = deepcopy(value)

    return result


# NUTRITIONAL CONTEXT FIXTURES


def build_nutritional_context(
    overrides: dict[str, Any] | None = None,
) -> NutritionalContext:
    """Build a consistent and configurable nutritional context."""

    data = _merge_data(
        DEFAULT_NUTRITIONAL_CONTEXT,
        overrides or {},
    )

    return NutritionalContext.model_validate(data)


# RECEIVED AGENT RESULT FIXTURES


def build_knowledge_result(
    result_id: str = "result_01",
    status: str = "success",
    payload_overrides: dict[str, Any] | None = None,
) -> ReceivedAgentResult:
    """Build a controlled knowledge agent result."""

    payload: dict[str, Any] = {
        "status": status,
    }

    if status == "success":

        payload.update({
            "answer": "Oatmeal contains dietary fiber.",
            "sources": [
                {
                    "document_id": "doc_01",
                },
            ],
        })

    payload = _merge_data(
        payload,
        payload_overrides or {},
    )

    return ReceivedAgentResult(
        result_id=result_id,
        source_agent="knowledge",
        payload=payload,
    )


def build_planner_result(
    result_id: str = "result_01",
    food_name: str = "Oatmeal",
    calories_kcal: float = 350,
    payload_overrides: dict[str, Any] | None = None,
    food_facts_overrides: dict[str, Any] | None = None,
    bayes_requests: list[dict[str, Any]] | None = None,
    include_food_facts: bool = True,
) -> ReceivedAgentResult:
    """Build a controlled planner result with structured food facts."""

    payload = _merge_data(
        {
            "status": "success",
            "candidate_food": food_name,
            "estimated_calories_kcal": calories_kcal,
        },
        payload_overrides or {},
    )

    food_facts = _merge_data(
        {
            "name": food_name,
            "ingredients": ["Oats"],
            "allergens": [],
            "calories_kcal": calories_kcal,
            "data_source": "database",
        },
        food_facts_overrides or {},
    )

    return ReceivedAgentResult(
        result_id=result_id,
        source_agent="planner",
        payload=payload,
        food_facts=(
            food_facts
            if include_food_facts
            else None
        ),
        bayes_requests=deepcopy(
            bayes_requests or [],
        ),
    )


def build_vision_result(
    result_id: str = "result_01",
    food_name: str = "Apple",
    score: float = 1.5,
    status: str = "identified",
    success: bool = True,
    payload_overrides: dict[str, Any] | None = None,
) -> ReceivedAgentResult:
    """Build a controlled vision agent result."""

    payload = _merge_data(
        {
            "success": success,
            "status": status,
            "predictions": [
                {
                    "food": food_name,
                    "score": score,
                    "score_type": "svm_decision_score",
                },
            ],
            "message": "Controlled vision result.",
        },
        payload_overrides or {},
    )

    return ReceivedAgentResult(
        result_id=result_id,
        source_agent="vision",
        payload=payload,
    )


# VALIDATION REQUEST FIXTURES


def build_validation_request(
    results: list[ReceivedAgentResult],
    query: str = DEFAULT_QUERY,
    nutritional_context: NutritionalContext | None = None,
    use_default_context: bool = True,
) -> AnalysisValidationRequest:
    """Build an isolated analysis and validation request."""

    if (
        nutritional_context is None
        and use_default_context
    ):
        nutritional_context = (
            build_nutritional_context()
        )

    return AnalysisValidationRequest(
        query=query,
        nutritional_context=deepcopy(
            nutritional_context,
        ),
        results=[
            result.model_copy(deep=True)
            for result in results
        ],
    )


# VALIDATED RESULT FIXTURES


def build_validated_result(
    result_id: str = "result_01",
    source_agent: str = "planner",
    status: ValidationStatus = "approved",
    overrides: dict[str, Any] | None = None,
) -> ValidatedAgentResult:
    """Build a controlled individual validation result."""

    data = _merge_data(
        {
            "result_id": result_id,
            "source_agent": source_agent,
            "status": status,
            "summary": "Controlled validation result.",
        },
        overrides or {},
    )

    return ValidatedAgentResult.model_validate(data)


def build_validation_response(
    results: list[ValidatedAgentResult],
    query: str = DEFAULT_QUERY,
) -> AnalysisValidationResult:
    """Build a validation response with a consistent overall status."""

    isolated_results = [
        result.model_copy(deep=True)
        for result in results
    ]

    return AnalysisValidationResult(
        query=query,
        status=derive_overall_status(
            isolated_results,
        ),
        summary="Controlled validation response.",
        results=isolated_results,
    )


# RESULT COMPARISON FIXTURES


def build_comparison(
    first_result_id: str = "result_01",
    second_result_id: str = "result_02",
    comparison_type: ComparisonType = "same_food_calories",
    scope_id: str = "food_portion_001",
) -> ResultComparison:
    """Build an explicit relationship between agent results."""

    return ResultComparison(
        first_result_id=first_result_id,
        second_result_id=second_result_id,
        comparison_type=comparison_type,
        scope_id=scope_id,
    )


# RESULT HANDLING REQUEST FIXTURES


def build_handling_request(
    validation_request: AnalysisValidationRequest,
    comparisons: list[ResultComparison] | None = None,
) -> ResultHandlingRequest:
    """Build an isolated result handling request."""

    return ResultHandlingRequest(
        validation_request=validation_request.model_copy(
            deep=True,
        ),
        comparisons=[
            comparison.model_copy(deep=True)
            for comparison in (comparisons or [])
        ],
    )


# RESULT ISSUE FIXTURES


def build_issue(
    code: str = "CONTROLLED_ISSUE",
    category: IssueCategory = "warning",
    severity: FindingSeverity = "warning",
    source: FindingSource = "direct_validation",
    blocking: bool = False,
    affected_result_ids: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
    message: str = "Controlled result issue.",
) -> ResultIssue:
    """Build a controlled structured result issue."""

    return ResultIssue(
        category=category,
        severity=severity,
        code=code,
        message=message,
        source=source,
        affected_result_ids=(
            deepcopy(affected_result_ids)
            if affected_result_ids is not None
            else ["result_01"]
        ),
        blocking=blocking,
        metadata=deepcopy(metadata or {}),
    )