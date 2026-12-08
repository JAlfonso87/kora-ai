from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

from app.toolbox_module.planner_tools.models.input_models_planner import MealRegistrationInput, GoalArchtypeInput

from app.toolbox_module.planner_tools.tool_functions_planner import PlannerTools

def register_new_meal(args: MealRegistrationInput, nutritional_context: NutritionalContext, food_context: FoodContext):
    """ Takes the description of a meal given by the user and transforms it into a structured output. """
    nutritional_context = NutritionalContext.model_validate(nutritional_context) if nutritional_context is not None else None
    food_context = FoodContext.model_validate(food_context) if food_context is not None else None
    return PlannerTools.register_new_meal(nutritional_context, food_context, args)

def calculate_current_consumption(nutritional_context: NutritionalContext, food_context: FoodContext):
    """ Takes the contextual information about food consumed by the user and registered macronutrients to calculate current consumption 
        by the moment of the request. """
    nutritional_context = NutritionalContext.model_validate(nutritional_context) if nutritional_context is not None else None
    food_context = FoodContext.model_validate(food_context) if food_context is not None else None
    return PlannerTools.calculate_current_consumption(nutritional_context, food_context)
                    
def calculate_nutritional_requirements(args: GoalArchtypeInput, nutritional_context: NutritionalContext, food_context: FoodContext):
    """ Estimates proper nutritional goals based on the user's activity level. """
    nutritional_context = NutritionalContext.model_validate(nutritional_context) if nutritional_context is not None else None
    food_context = FoodContext.model_validate(food_context) if food_context is not None else None
    return PlannerTools.calculate_nutritional_requirements(nutritional_context, food_context, args)

def calculate_remaining_nutrients(nutritional_context: NutritionalContext, food_context: FoodContext):
    """ Compares the current consumption aganst the nutritional goals to calculate the remaining nutrients left for the day. """
    nutritional_context = NutritionalContext.model_validate(nutritional_context) if nutritional_context is not None else None
    food_context = FoodContext.model_validate(food_context) if food_context is not None else None
    return PlannerTools.calculate_remaining_nutrients(nutritional_context, food_context)