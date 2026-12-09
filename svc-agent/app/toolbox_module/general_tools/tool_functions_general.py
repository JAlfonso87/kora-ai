from app.toolbox_module.general_tools.models.input_models_general import PlannerQuery
from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

from app.ai_module.agents.planner.planner_agent import PlannerAgent
from app.ai_module.agents.knowledge.knowledge_agent import KnowledgeAgent

from app.toolbox_module.general_tools.models.output_models_general import SubAgentToolResponse

class Tools():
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
        

    
