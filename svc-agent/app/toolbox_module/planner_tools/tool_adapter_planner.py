from app.toolbox_module.planner_tools.models.input_models_planner import (
    MealRegistrationInput,
    GoalArchtypeInput
)

from app.toolbox_module.planner_tools.tool_functions_planner import PlannerTools


class PlannerToolsAdapter:

    def __init__(self, planner_tools: PlannerTools):
        self.planner_tools = planner_tools

    def register_new_meal(
        self,
        session_id: str,
        args: MealRegistrationInput
    ):
        return self.planner_tools.register_new_meal(
            session_id,
            args
        )

    def calculate_current_consumption(
        self,
        session_id: str
    ):
        nutritional_context = (
            self.planner_tools.nutritional_context_manager.get_context(session_id)
        )

        food_context = (
            self.planner_tools.food_context_manager.get_context(session_id)
        )

        return self.planner_tools.calculate_current_consumption(
            food_context
        )

    def calculate_nutritional_requirements(
        self,
        session_id: str,
        args: GoalArchtypeInput
    ):
        return self.planner_tools.calculate_nutritional_requirements(
            args
        )

    def calculate_remaining_nutrients(
        self,
        session_id: str
    ):
        nutritional_context = (
            self.planner_tools.nutritional_context_manager.get_context(session_id)
        )

        return self.planner_tools.calculate_remaining_nutrients(
            nutritional_context
        )
