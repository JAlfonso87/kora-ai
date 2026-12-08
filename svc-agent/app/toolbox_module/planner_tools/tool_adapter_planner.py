from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

from app.context_module.food_profile.models import Meal
from app.toolbox_module.planner_tools.models.input_models_planner import MealRegistrationInput, GoalArchtypeInput

from app.toolbox_module.planner_tools.tool_functions_planner import PlannerTools

def register_new_meal(nutritional_context: NutritionalContext, food_context: FoodContext, args: MealRegistrationInput) -> Meal:
    nutritional_context = NutritionalContext.model_validate(nutritional_context)
    food_context = FoodContext.model_validate(food_context)
    return PlannerTools.register_new_meal(nutritional_context, food_context, args)

def calculate_current_consumption(nutritional_context: NutritionalContext, food_context: FoodContext):
    nutritional_context = NutritionalContext.model_validate(nutritional_context)
    food_context = FoodContext.model_validate(food_context)
    return PlannerTools.calculate_current_consumption(nutritional_context, food_context)
                    
def calculate_nutritional_requirements(nutritional_context: NutritionalContext, food_context: FoodContext, args: GoalArchtypeInput):
    nutritional_context = NutritionalContext.model_validate(nutritional_context)
    food_context = FoodContext.model_validate(food_context)
    return PlannerTools.calculate_nutritional_requirements(nutritional_context, food_context, args)

def calculate_remaining_nutrients(nutritional_context: NutritionalContext, food_context: FoodContext):
    nutritional_context = NutritionalContext.model_validate(nutritional_context)
    food_context = FoodContext.model_validate(food_context)
    return PlannerTools.calculate_remaining_nutrients(nutritional_context, food_context)