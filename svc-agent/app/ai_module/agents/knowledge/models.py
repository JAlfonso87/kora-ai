from typing import Literal, Any
from pydantic import BaseModel, Field

class KnowledgeAgentResult(BaseModel):
    status: Literal[
        "success",
        "no_information",
        "error",
    ]

    query: str

    answer: str | None = None

    sources: list[dict[str, Any]] = Field(
        default_factory=list
    )

class KnowledgeEvidenceValidation(BaseModel):
    is_sufficient: bool = Field(
        description=(
            "Indicates whether the retrieved documentary "
            "evidence is sufficient to answer the query."
        )
    )

    reason: str = Field(
        min_length=1,
        description=(
            "Explanation of why the retrieved evidence "
            "is sufficient or insufficient."
        )
    )