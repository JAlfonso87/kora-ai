from app.toolbox_module.general_tools.tool_pack_general import TOOLPACK_SPECS
from app.toolbox_module.bayes_tools.tool_functions_bayes import BayesTool

from app.ai_module.agents.planner.planner_agent import PlannerAgent
from app.ai_module.agents.knowledge.knowledge_agent import KnowledgeAgent

from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

class ToolHandler:
    def __init__(self, nutritional_context: NutritionalContext, food_context: FoodContext, planner_agent: PlannerAgent, knowledge_agent: KnowledgeAgent):
        self.nutritional_context = nutritional_context
        self.food_context = food_context,
        self.planner_agent = planner_agent
        self.knowledge_agent = knowledge_agent
        self.bayes_tool = BayesTool()
        
    async def handle(self, tool_call: dict, contextual_messages: list):
        # Get the tool name and arguments from the LLM response.

        print(f"(GENERAL TOOL HANDLER): EXECUTING GENERAL TOOL '{tool_call["name"]}' WITH ARGUMENTS: {[tool_call["args"]]}")

        tool_name = tool_call["name"]
        arguments = tool_call["args"]

        payload = {
            "content": None,
            "nutritional_context": self.nutritional_context,
            "food_context": self.food_context
        }

        # Get the tool specification.
        tool = TOOLPACK_SPECS[tool_name]

        # Validate the arguments using the corresponding Pydantic model.
        params = tool["params_model"] if not arguments else tool["params_model"].model_validate(arguments)

        match tool_name:
            case "bayes_reasoning":
                return self.bayes_tool.bayes_reasoning_query(
                    context=self.nutritional_context,
                    params=params,
                )
            case "delegate_to_planner_agent":
                result = await tool["function"](self.planner_agent, self.nutritional_context, self.food_context, contextual_messages, params)
            case "delegate_to_knowledge_agent":
                result = await tool["function"](self.knowledge_agent, self.nutritional_context, contextual_messages, params)
            case _:
                result = tool["function"](self.nutritional_context, params) if params is not None else tool["function"](self.nutritional_context)
        
        payload["content"] = result

        print(f"\nfunction: 'general_handler' ")
        print(f"returning: {payload}")
        
        return payload