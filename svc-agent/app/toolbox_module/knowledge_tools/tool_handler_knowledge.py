import json

from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

from app.toolbox_module.knowledge_tools.tool_pack_knowledge import TOOLPACK_SPECS_KNOWLEDGE

class ToolHandlerKnowledge:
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
        tool_name = tool_call.get("name")
        tool_args = tool_call.get("args")

        print(f"\nHANDLING KNOWLEDGE TOOL '{tool_name}' WITH ARGUMENTS: {tool_args}")

        tool = self.tools[tool_name]
        result = await tool.ainvoke(tool_args)

        print(f"\nFINISHED HANDLING OF KNOWLEDGE TOOL '{tool_name}'")
        print(f"RETURNING: {result[-1]["text"]}")

        return json.loads(result[-1]["text"])


