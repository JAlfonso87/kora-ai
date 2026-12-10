from langchain.messages import SystemMessage

from app.ai_module.memory_manager.memory import Memory
from app.ai_module.agents.planner.preloader import PlannerModelPreloader

from app.toolbox_module.general_tools.models.output_models_general import SubAgentToolResponse, PlannerExecutionResponse
from app.toolbox_module.planner_tools.tool_handler_planner import ToolHandlerPlanner

from app.inference_module.evaluators.rule_evaluator import RuleEngine

from langchain.mcp import MCPAdapter
from langchain_core.messages import SystemMessage

class PlannerAgent:

    def __init__(
        self,
        session_id: str = None,
        model=None,
        memory=None,
        nutritional_context=None,
        food_context=None,
        tool_handler=None,
        rule_engine=None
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
        nutritional_context,
        food_context
    ):

        async with MCPAdapter("http://localhost:8011/mcp") as client:
            tools = await client.list_tools()

        model = PlannerModelPreloader().chain
        memory = Memory(session_id=session_id)
        tool_handler = ToolHandlerPlanner(tools, session_id)
        rule_engine = RuleEngine(session_id, nutritional_context, food_context)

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

        nutritional_context = args["nutritional_context"]
        food_context = args["food_context"]

        payload = {
            "contextual_messages": args["contextual_messages"],
            "nutritional_context": nutritional_context,
            "food_context": food_context,
            "query": args["query"],
            "rule_messages": rule_messages
        }

        response = self.model.invoke(payload)

        if response.tool_calls:

            for tool_call in response.tool_calls:

                result = await self.tool_handler.handle(tool_call)
                tool_messages.extend(result.results)

                if result.nutritional_context is not None:
                    nutritional_context = result.nutritional_context

                if result.food_context is not None:
                    food_context = result.food_context

                rule_messages = self.rule_engine.get_evaluation_results()

        return PlannerExecutionResponse(
            results = tool_messages,
            nutritional_context = nutritional_context,
            food_context = food_context
        )





    