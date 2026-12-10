from typing import Literal
from pydantic import BaseModel, Field
from app.context_module.food_profile.models import FoodContext
from app.context_module.nutritional_profile.models import NutritionalContext

class SubAgentToolResponse(BaseModel):
    action: str = Field(
        description="Action executed successfully by tool"
    )
    content: dict = Field(
        description="Final structured result from the sub-agent execution."
    )

class PlannerExecutionResponse(BaseModel):
    results: list[SubAgentToolResponse] = Field(
        description = "List of tool results stored after execution."
    )
    nutritional_context: NutritionalContext | None = Field(
        default = None,
        description = "Updated nutritional context after the tool execution workflow."
    )
    food_context: FoodContext | None = Field(
        default = None,
        description = "Updated food context after the tool execution workflow."
    )


""" -- ARTIFICIAL VISION TOOLS -- """

class VisionPrediction(BaseModel):
    food: str
    score: float
    score_type: Literal["svm_decision_score"]

class VisionToolResult(BaseModel):
    success: bool
    status: Literal["identified", "uncertain", "error"]
    predictions: list[VisionPrediction] = Field(default_factory=list)
    message: str
    error_code: str | None = None

class FoodClassificationResult(BaseModel):
    food: str
    score: float