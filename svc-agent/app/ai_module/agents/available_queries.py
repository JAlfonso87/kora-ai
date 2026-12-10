from typing import Literal, TypeAlias

PlannerAvailableQueries: TypeAlias = Literal[
    "UPDATE_FOOD_CONTEXT",
    "UPDATE_NUTRITIONAL_GOALS",
] | None

KnowledgeAvailableQueries: TypeAlias = Literal[
    "RAG_QUERY"
] | None