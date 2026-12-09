from app.toolbox_module.general_tools.models.input_models_general import NutritionalContextUpdate, PlannerQuery, FoodContextUpdate
from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext
from app.context_module.context_db.queries.update.main_queries import update_nutritional_context as nctx
from app.context_module.context_db.queries.update.main_queries import update_food_context as fctx

from app.ai_module.agents.planner.planner_agent import PlannerAgent
from app.ai_module.agents.knowledge.knowledge_agent import KnowledgeAgent

from app.toolbox_module.general_tools.models.output_models_general import SubAgentToolResponse

class Tools():
    def update_nutritional_context(
        session_id: str,
        context: NutritionalContext,
        update: NutritionalContextUpdate,
        consumption_update: bool = False,
        goal_update: bool = False
    ) -> NutritionalContext:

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

        nctx(session_id, context)    

        print(f"\nfunction: 'update_nutritional_context' ")
        print(f"returning: {context}")

        return context

    def update_food_context(
        session_id: str,
        context: FoodContext,
        update: FoodContextUpdate
    ) -> FoodContext:
        
        if context is None:
            context = FoodContext()

        if update.meals is not None:
            if context.meals is None:
                context.meals = []

            context.meals.extend(update.meals)

        fctx(session_id, context)    

        print(f"\nfunction: 'update_food_context' ")
        print(f"returning: {context}")

        return context

    async def delegate_to_planner_agent(
            planner_agent: PlannerAgent, 
            nutritional_context: NutritionalContext, 
            food_context: FoodContext,
            contextual_messages: list, 
            args: PlannerQuery
        ) -> list[SubAgentToolResponse]:
        
        result = await planner_agent.invoke({
            "contextual_messages": contextual_messages,
            "nutritional_context": nutritional_context,
            "food_context": food_context,
            "query": args.query
        })

        print(f"\nfunction: 'delegate_to_planner_agent' ")
        print(f"returning: {result}")
        
        return result

    def delegate_to_knowledge_agent(
            knowledge_agent: KnowledgeAgent, 
            nutritional_context: NutritionalContext, 
            contextual_messages: list, 
            args: PlannerQuery
        ) -> list[SubAgentToolResponse]:
            
        result = knowledge_agent.invoke({
            "contextual_messages": contextual_messages,
            "context": nutritional_context,
            "query": args.query
        })
    
        print(f"\nfunction: 'delegate_to_knowledge_agent' ")
        print(f"returning: {result}")
            
        return result
        

    
