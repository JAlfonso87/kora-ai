from dotenv import load_dotenv
import json

from langchain_core.messages import ToolMessage

from app.ai_module.memory_manager.memory import Memory
from app.ai_module.agents.general.preloader import ModelPreloader

from app.context_module.nutritional_profile.manager import NutritionalContextManager
from app.context_module.nutritional_profile.enforcer import context_enforcer
from app.context_module.food_profile.enforcer import food_context_enforcer

from app.context_module.food_profile.manager import FoodContextManager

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

        planner_agent = await PlannerAgent.create(session_id, nutritional_context, food_context)
        knowledge_agent = await KnowledgeAgent.create(session_id, nutritional_context, food_context)

        tool_handler = ToolHandler(nutritional_context, food_context, planner_agent, knowledge_agent)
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
        
        self.memory.add_message("user", message)
        tool_messages = []
        last_vision_result = None

        while True:

            self.nutritional_context = context_enforcer(self.nutritional_context, self.nutritional_context_manager, self.session_id, self.memory.get_last_messages())

            msg = self.model.invoke({
                "message": message,
                "nutritional_context": self.nutritional_context,
                "history": self.memory.get_history(),
                "tool_messages": tool_messages,
            })
            print(f"\nAGENT: {msg.content}")

            if not msg.tool_calls:
                assistant_content = msg.content or ""
                self.memory.add_message("assistant", assistant_content)
                print(f"\nCONTEXTS AFTER EXECUTION OF GENERAL AGENT: ")
                print(f"NUTRITIONAL CONTEXT: {self.nutritional_context}")
                print(f"FOOD CONTEXT: {self.food_context}")
                return assistant_content, last_vision_result

            tool_messages.append(msg)

            for tool_call in msg.tool_calls:
                args = tool_call.get("args")
                query = args["query"] if args else None

                contextual_messages = self.memory.get_last_messages(limit=1) if query == "UPDATE_FOOD_CONTEXT" else self.memory.get_last_messages()

                result = await self.tool_handler.handle(tool_call, contextual_messages)

                print(f"CURRENT CONTEXTS AFTER GENERAL HANDLING:")
                print(f"NUTRITIONAL CONTEXT: {self.nutritional_context}")
                print(f"FOOD CONTEXT: {self.food_context}")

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
                            case "REGISTERED_NUTRITIONAL_GOALS":
                                self.nutritional_context = context_enforcer(self.nutritional_context, self.nutritional_context_manager, self.session_id, [message.model_dump()], goal_update = True)
                            case "REGISTERED_NEW_MEAL":
                                self.food_context = FoodContextManager().get_context(self.session_id)
                    continue

                if tool_call["name"] == "load_and_analyze_picture":

                    vision_content = result.get("content") if isinstance(result, dict) else result
                    if isinstance(vision_content, dict) and "status" in vision_content:
                        last_vision_result = vision_content

                self.nutritional_context_manager.save_context(self.session_id, self.nutritional_context)

                if tool_call["name"] == "delegate_to_knowledge_agent":
                    tool_content = result["content"][-1].model_dump()
                else:
                    tool_content = result["content"]
                
                tool_messages.append(
                    ToolMessage(
                        content=json.dumps(
                            tool_content,
                            ensure_ascii=False
                        ),
                        tool_call_id=tool_call["id"]
                    )
                )
