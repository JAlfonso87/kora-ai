
from app.toolbox_module.general_tools.tool_pack_general import TOOLPACK_SPECS
from app.toolbox_module.bayes_tools.tool_functions_bayes import BayesTool

from app.ai_module.agents.planner.planner_agent import PlannerAgent
from app.ai_module.agents.knowledge.knowledge_agent import KnowledgeAgent

from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext


class ToolHandler:

    def __init__(
        self,
        nutritional_context: NutritionalContext,
        food_context: FoodContext,
        planner_agent: PlannerAgent,
        knowledge_agent: KnowledgeAgent
    ):

        self.nutritional_context = nutritional_context
        self.food_context = food_context

        self.planner_agent = planner_agent
        self.knowledge_agent = knowledge_agent

        self.bayes_tool = BayesTool()

    async def handle(
        self,
        tool_call: dict,
        contextual_messages: list
    ):

        tool_name = tool_call["name"]
        arguments = tool_call.get("args") or {}

        print(
            f"\nHANDLING GENERAL TOOL '{tool_name}' "
            f"WITH ARGUMENTS: {arguments}"
        )

        tool = TOOLPACK_SPECS[tool_name]

        # Resolve parameters
        params_model = tool.get("params_model")

        if params_model is None:
            params = None

        elif arguments:
            params = params_model.model_validate(arguments)

        else:
            params = params_model()

        # Execute tool
        match tool_name:

            case "bayes_reasoning":

                content = self.bayes_tool.bayes_reasoning_query(
                    context=self.nutritional_context,
                    params=params
                )

            case "delegate_to_planner_agent":

                result = await tool["function"](
                    self.planner_agent,
                    self.nutritional_context,
                    self.food_context,
                    contextual_messages,
                    params
                )

                if result.nutritional_context is not None:
                    self.nutritional_context = result.nutritional_context

                if result.food_context is not None:
                    self.food_context = result.food_context

                content = result.results

            case "delegate_to_knowledge_agent":

                content = await tool["function"](
                    self.knowledge_agent,
                    self.nutritional_context,
                    contextual_messages,
                    params
                )

            case _:

                content = (
                    tool["function"](
                        self.nutritional_context
                    )
                    if params is None
                    else tool["function"](
                        self.nutritional_context,
                        params
                    )
                )

        payload = {
            "content": content,
            "nutritional_context": self.nutritional_context,
            "food_context": self.food_context
        }

        print(
            f"\nFINISHED HANDLING OF GENERAL TOOL '{tool_name}'"
        )

        print(f"\nRETURNING: {payload}")

        return payload
