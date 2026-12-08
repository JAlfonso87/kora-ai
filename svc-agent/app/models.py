from fastapi import File, UploadFile
from pydantic import BaseModel, field_validator
from typing import Any
from app.context_module.nutritional_profile.models import (
    NutritionalContext,
)


class AgentRequest(BaseModel):
    message: str
    session_id: str | None = None
    nutritional_context: NutritionalContext | None = None
    image: UploadFile | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message cannot be empty")

        return value.strip()


class AgentResponse(BaseModel):
    response: str
    session_id: str | None = None
    vision_result: dict[str, Any] | None = None