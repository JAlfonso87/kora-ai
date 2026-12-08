import json 

from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

from app.toolbox_module.planner_tools.tool_pack_planner import TOOLPACK_SPECS_PLANNER

class ToolHandlerPlanner:

    def __init__(
        self,
        tools,
        nutritional_context: NutritionalContext,
        food_context: FoodContext
    ):
        self.tools = {
            tool.name: tool
            for tool in tools
        }

        self.nutritional_context = nutritional_context
        self.food_context = food_context

    async def handle(self, tool_call: dict):
        print(f"(PLANNER TOOL HANDLER): EXECUTING GENERAL TOOL '{tool_call["name"]}' WITH ARGUMENTS: {[tool_call["args"]]}")

        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        arguments = {
            "nutritional_context": self.nutritional_context.model_dump(),
            "food_context": self.food_context.model_dump(),
            "args": tool_args["args"],
        }

        print("CORRECTED ARGUMENTS")
        print(arguments)

        tool = self.tools[tool_name]
        result = await tool.ainvoke(arguments)

        print("PLANNER HANDLER RESULT: ")
        print(json.loads(result[-1]["text"]))

        print(f"\nRESULT TYPE: {type(json.loads(result[-1]["text"]))}")

        return json.loads(result[-1]["text"])

