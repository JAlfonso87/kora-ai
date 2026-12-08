from dotenv import load_dotenv
import json
import uuid

from langchain_core.messages import ToolMessage

from app.ai_module.memory_manager.memory import Memory
from app.ai_module.agents.general.preloader import ModelPreloader

from app.context_module.nutritional_profile.manager import NutritionalContextManager
from app.context_module.nutritional_profile.enforcer import context_enforcer

from app.context_module.food_profile.manager import FoodContextManager
from app.context_module.food_profile.enforcer import food_context_enforcer

from app.ai_module.agents.planner.planner_agent import PlannerAgent
from app.ai_module.agents.knowledge.knowledge_agent import KnowledgeAgent

from app.toolbox_module.general_tools.tool_handler_general import ToolHandler

load_dotenv()

class GeneralAgent:
    def __init__(
        self,
        session_id,
        model,
        memory,
        nutritional_context_manager,
        nutritional_context,
        food_context_manager,
        food_context,
        tool_handler
    ):
        self.session_id = session_id
        self.model = model
        self.memory = memory

        self.nutritional_context_manager = nutritional_context_manager
        self.nutritional_context = nutritional_context

        self.food_context_manager = food_context_manager
        self.food_context = food_context

        self.tool_handler = tool_handler

    @classmethod
    async def create(cls, session_id):
        memory = Memory(session_id)

        nutritional_context_manager = NutritionalContextManager()
        nutritional_context = nutritional_context_manager.get_context(session_id)

        food_context_manager = FoodContextManager()
        food_context = food_context_manager.get_context(session_id)

        planner_agent = await PlannerAgent.create(
            session_id,
            nutritional_context,
            food_context
        )

        knowledge_agent = await KnowledgeAgent.create(
            session_id,
            nutritional_context,
            food_context
        )

        tool_handler = ToolHandler(
            nutritional_context,
            food_context,
            planner_agent,
            knowledge_agent
        )

        model = ModelPreloader().chain

        return cls(
            session_id,
            model,
            memory,
            nutritional_context_manager,
            nutritional_context,
            food_context_manager,
            food_context,
            tool_handler
        )
    
    async def generate_response(
        self,
        message: str,
    ) -> tuple[str, str, dict | None]:
        """
        Generates an LLM response using conversation memory,
        nutritional context, and available tools.

        Returns:
            A tuple containing the LLM response and the session ID used.
        """

        # Stores the current user message.
        self.memory.add_message("user", message)

        # Initializes the messages used during tool execution.
        tool_messages = []

        # Stores the last result returned by the vision tool.
        last_vision_result = None

        while True:

            context_enforcer(self.nutritional_context_manager, self.session_id, self.memory.get_last_messages())

            # Generates the LLM response using the current context,
            # conversation history, and tool execution history.

            msg = self.model.invoke({
                "message": message,
                "nutritional_context": self.nutritional_context,
                "history": self.memory.get_history(),
                "tool_messages": tool_messages,
            })
            print("AGENT:", msg.content)

            # Returns the final response when the LLM does not request any tools.
            if not msg.tool_calls:
                assistant_content = msg.content or ""
                self.memory.add_message("assistant", assistant_content)
                return assistant_content, last_vision_result

            # Stores the AI message containing the requested tool calls
            # so their results can be linked back to the original calls.
            tool_messages.append(msg)

            # Executes every tool requested by the LLM.
            for tool_call in msg.tool_calls:

                # Executes the requested application tool using
                # the current nutritional context.
                result = await self.tool_handler.handle(tool_call = tool_call, contextual_messages = self.memory.get_last_messages())

                if tool_call["name"] == "delegate_to_planner_agent":
                    for message in result["content"]:
                        tool_messages.append(
                            ToolMessage(
                                content=json.dumps(
                                    message.model_dump(),
                                    ensure_ascii=False
                                ),
                                tool_call_id=tool_call["id"]
                            )
                        )
                        match message.action:
                            case "REGISTERED_NEW_MEAL":
                                food_context_enforcer(self.food_context_manager, self.session_id, [message.model_dump()])
                            case "CALCULATED_CURRENT_CONSUMPTION":
                                context_enforcer(self.nutritional_context_manager, self.session_id, [message.model_dump()], consumption_update = True)
                            case "REGISTERED_NUTRITIONAL_GOALS" | "CALCULATED_REMAINING_NUTRIENTS":
                                context_enforcer(self.nutritional_context_manager, self.session_id, [message.model_dump()], goal_update = True)

                    continue

                # Captures the result returned by the vision tool.
                if tool_call["name"] == "load_and_analyze_picture":

                    vision_content = (
                        result.get("content")
                        if isinstance(result, dict)
                        else result
                    )

                    if isinstance(vision_content, dict) and "status" in vision_content:
                        last_vision_result = vision_content

                # Saves the nutritional context returned by the tool.
                self.nutritional_context_manager.save_context(
                    session_id = self.session_id,
                    context = self.nutritional_context
                )

                tool_content = result["content"]

                # Sends the tool result back to the LLM and associates it
                # with the corresponding tool call through its ID.
                tool_messages.append(
                    ToolMessage(
                        content=json.dumps(
                            tool_content,
                            ensure_ascii=False
                        ),
                        tool_call_id=tool_call["id"]
                    )
                )
