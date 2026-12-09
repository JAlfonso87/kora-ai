from langchain.messages import SystemMessage

from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

from app.ai_module.memory_manager.memory import Memory
from app.ai_module.agents.planner.preloader import PlannerModelPreloader

from app.toolbox_module.planner_tools.tool_handler_planner import ToolHandlerPlanner
from app.inference_module.evaluators.rule_evaluator import RuleEngine

from app.toolbox_module.general_tools.models.output_models_general import SubAgentToolResponse

from langchain.mcp import MCPAdapter

class PlannerAgent:
    def __init__(
            self, 
            session_id: str = None, 
            model = None, 
            memory: Memory = None,
            nutritional_context: NutritionalContext | None = None, 
            food_context: FoodContext | None = None,
            tool_handler: ToolHandlerPlanner = None,
            rule_engine: RuleEngine = None
        ):
        
        self.session_id = session_id
        self.model = model
        self.memory = memory

        self.nutritional_context = nutritional_context
        self.food_context = food_context
        
        self.tool_handler = tool_handler
        self.rule_engine = rule_engine

    @classmethod
    async def create(
        cls,
        session_id: str,
        nutritional_context: NutritionalContext | None,
        food_context: FoodContext | None
    ):

        async with MCPAdapter("http://localhost:8011/mcp") as client:
            tools = await client.list_tools()

        model = PlannerModelPreloader(tools).chain
        memory = Memory(session_id=session_id)

        tool_handler = ToolHandlerPlanner(
            tools=tools,
            session_id=session_id
        )

        rule_engine = RuleEngine(
            session_id,
            nutritional_context,
            food_context
        )

        return cls(
            session_id,
            model,
            memory,
            nutritional_context,
            food_context,
            tool_handler,
            rule_engine
        )

    async def invoke(self, args: dict):
        rule_messages: list[SystemMessage] = []
        tool_messages: list[SubAgentToolResponse] = []

        while True:
            payload = {
                "contextual_messages": args["contextual_messages"],
                "nutritional_context": args["nutritional_context"],
                "food_context": args["food_context"],
                "query": args["query"],
                "rule_messages": rule_messages
            }

            response = self.model.invoke(payload)

            if not response.tool_calls:
                return tool_messages

            tool_responses = []

            for tool_call in response.tool_calls:

                results = await self.tool_handler.handle(
                    tool_call=tool_call
                )

                tool_responses.extend(results)
                rule_messages = self.rule_engine.get_evaluation_results()
                tool_messages.extend(tool_responses)

            return tool_messages





    