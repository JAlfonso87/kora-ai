from app.toolbox_module.general_tools.models.input_models_general import NutritionalContextUpdate, FoodContextUpdate
from app.context_module.food_profile.models import FoodContext
from app.context_module.nutritional_profile.models import NutritionalContext

from app.context_module.context_db.queries.update.main_queries import update_nutritional_context as nctx
from app.context_module.context_db.queries.update.main_queries import update_food_context as fctx

class ToolsContext:
    def update_nutritional_context(
            session_id: str,
            context: NutritionalContext,
            update: NutritionalContextUpdate,
            consumption_update: bool = False,
            goal_update: bool = False
        ) -> NutritionalContext:
            print(f"\nCALLING FUNCTION 'update_nutritional_context' WITH ARGUMENTS 'session_id': {session_id}, 'context': {context}, 'update': {update}, 'consumption_update': {consumption_update}, 'goal_update': {goal_update}")

            if context is None:
                context = NutritionalContext()
    
            if update.user_profile is not None:
                context.user_profile = update.user_profile
    
            if update.food_preferences is not None:
                context.food_preferences = update.food_preferences
    
            if update.food_restrictions is not None:
                context.food_restrictions = update.food_restrictions
    
            if goal_update is True:
                if update.goals is not None:
                    context.goals = update.goals
                if update.remaining_nutrients is not None:
                    context.remaining_nutrients = update.remaining_nutrients
    
            if consumption_update is True:
                if update.current_consumption is not None:
                    context.current_consumption = update.current_consumption
                if update.remaining_nutrients is not None:
                    context.remaining_nutrients = update.remaining_nutrients
    
            nctx(session_id, context)    
    
            print(f"\nFINISHED EXECUTION OF FUNCTION 'update_nutritional_context'")
            print(f"RETURNING: {context}")
    
            return context
    
    def update_food_context(
        session_id: str,
        context: FoodContext,
        update: FoodContextUpdate
    ) -> FoodContext:
        print(f"\nCALLING FUNCTION 'update_food_context' WITH ARGUMENTS 'session_id': {session_id}, 'context': {context}, 'update': {update}")

        if context is None:
            context = FoodContext()

        if update.meals is not None:
            if context.meals is None:
                context.meals = []

            context.meals.extend(update.meals)

        fctx(session_id, context)    

        print(f"\nFINISHED EXECUTION OF FUNCTION 'update_food_context'")
        print(f"RETURNING: {context}")

        return context
    