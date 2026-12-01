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