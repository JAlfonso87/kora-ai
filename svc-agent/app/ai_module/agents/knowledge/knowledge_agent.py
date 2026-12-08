import json
import logging

from langchain_core.messages import ToolMessage

from app.ai_module.agents.knowledge.models import KnowledgeAgentResult
from app.ai_module.agents.knowledge.preloader import KnowledgeModelPreloader

from app.toolbox_module.general_tools.models.output_models_general import SubAgentToolResponse
from app.ai_module.memory_manager.memory import Memory

from app.context_module.food_profile.models import FoodContext
from app.context_module.nutritional_profile.models import NutritionalContext

from app.toolbox_module.knowledge_tools.tool_handler_knowledge import ToolHandlerKnowledge
from app.toolbox_module.general_tools.models.output_models_general import SubAgentToolResponse

from langchain.mcp import MCPAdapter

logger = logging.getLogger(__name__)

class KnowledgeAgent:
    def __init__(
            self, 
            session_id: str, 
            preloader: KnowledgeModelPreloader, 
            model, 
            memory: Memory, 
            tool_handler: ToolHandlerKnowledge, 
            evidence_validation_chain, 
            answer_generation_chain, 
            nutritional_context: NutritionalContext | None, 
            food_context: FoodContext | None
            ):
        
        self.preloader: KnowledgeModelPreloader = preloader
        self.session_id: str = session_id
        self.model = model
        self.memory: Memory = memory

        self.nutritional_context: NutritionalContext = nutritional_context
        self.food_context: FoodContext = food_context

        self.tool_handler: ToolHandlerKnowledge = tool_handler
        self.evidence_validation_chain = evidence_validation_chain
        self.answer_generation_chain = answer_generation_chain

    @classmethod
    async def create(cls, session_id: str, nutritional_context: NutritionalContext | None, food_context: FoodContext | None):

        async with MCPAdapter("http://localhost:8012/mcp") as client:
            tools = await client.list_tools()

        preloader = KnowledgeModelPreloader(tools)
        model = preloader.chain
        memory = Memory(session_id)
        tool_handler = ToolHandlerKnowledge(tools, nutritional_context, food_context)
        evidence_validation_chain = preloader.evidence_validator_chain
        answer_generation_chain = preloader.answer_generation_chain

        return cls(session_id, preloader, model, memory, tool_handler, evidence_validation_chain, answer_generation_chain, nutritional_context, food_context)
    
    def invoke(self, args: dict):
        tool_messages: list[SubAgentToolResponse] = []
        try:
            payload = {
                "contextual_messages": args["contextual_messages"],
                "context": args["context"],
                "query": args["query"],
            }

            response = self.model.invoke(payload)

            if not response.tool_calls:
                logger.warning("The Knowledge Agent did not request the RAG Tool.")
                tool_messages = [SubAgentToolResponse(
                    action = "KNOWLEDGE_AGENT_ERROR",
                    content = {
                        "status": "KNOWLEDGE_AGENT_ERROR",
                        "reason": "The Knowledge Agent did not request the RAG Tool.",
                    }
                )]
                return tool_messages

            rag_result = None

            for tool_call in response.tool_calls:
                if tool_call["name"] != "rag_query":
                    continue

                result = SubAgentToolResponse(**self.tool_handler.handle(tool_call = tool_call))
                tool_messages.append(result)
                rag_result = tool_messages[-1].content


            if rag_result is None:
                tool_messages = [SubAgentToolResponse(
                    action = "RAG_QUERY_ERROR",
                    content = {
                        "status": "RAG_QUERY_ERROR",
                        "reason": "The knowledge retrieval tool was not executed.",
                    }
                )]
                return tool_messages

            results = rag_result["results"]

            if not results:
                tool_messages = [SubAgentToolResponse(
                    action = "RAG_QUERY_ERROR",
                    content = {
                        "status": "RAG_QUERY_ERROR",
                        "reason": "No information available.",
                    }
                )]
                return tool_messages

            evidence_validation = (
                self.evidence_validation_chain.invoke(
                    {
                        "query": rag_result["query"],
                        "evidence": json.dumps(
                            results,
                            ensure_ascii=False,
                        ),
                    }
                )
            )

            if not evidence_validation.is_sufficient:
                tool_messages = [SubAgentToolResponse(
                    action = "RAG_QUERY_ERROR",
                    content = {
                        "status": "RAG_QUERY_ERROR",
                        "reason": "Validation level is insufficient.",
                        "query": rag_result["query"]
                    }
                )] 
                return tool_messages
            
            final_response = self.answer_generation_chain.invoke(
                {
                    "query": rag_result["query"],
                    "evidence": json.dumps(
                        results,
                        ensure_ascii=False,
                    ),
                }
            )

            if not isinstance(final_response.content, str):
                tool_messages = [SubAgentToolResponse(
                    action = "RAG_QUERY_ERROR",
                    content = {
                        "status": "RAG_QUERY_ERROR",
                        "reason": "There was an error generating the RAG query response.",
                        "query": rag_result["query"]
                    }
                )] 
                return tool_messages

            answer = final_response.content.strip()

            if not answer:
                tool_messages = [SubAgentToolResponse(
                    action = "RAG_QUERY_ERROR",
                    content = {
                        "status": "RAG_QUERY_ERROR",
                        "reason": "There was an error generating the RAG query response.",
                        "query": rag_result["query"]
                    }
                )] 
                return tool_messages

            if answer == "INSUFFICIENT_EVIDENCE":
                tool_messages = [SubAgentToolResponse(
                    action = "RAG_QUERY_ERROR",
                    content = {
                        "status": "RAG_QUERY_ERROR",
                        "reason": "There's not enough evidence to validate the RAG query response.",
                        "query": rag_result["query"]
                    }
                )] 
                return tool_messages

            return tool_messages

        except Exception:
            logger.exception(
                "An error occurred during Knowledge Agent execution."
            )

            tool_messages = [SubAgentToolResponse(
                action = "RAG_QUERY_ERROR",
                content = {
                    "status": "RAG_QUERY_ERROR",
                    "reason": "Unhandled exception during RAG query function."
                }
            )] 
            return tool_messages
    """
    def generate_response(self, query: str) -> KnowledgeAgentResult:
        query = query.strip()

        if not query:
            return KnowledgeAgentResult(
                status="error",
                query=query,
                answer="Knowledge query cannot be empty.",
            )

        tool_messages = []

        try:
            response = self.model.invoke(
                {
                    "query": query,
                    "tool_messages": tool_messages,
                }
            )

            if not response.tool_calls:
                logger.warning(
                    "The Knowledge Agent did not request the RAG Tool."
                )

                return KnowledgeAgentResult(
                    status="error",
                    query=query,
                    answer=None,
                    sources=[],
                )

            tool_messages.append(response)

            rag_result = None

            for tool_call in response.tool_calls:
                if tool_call["name"] != "rag_query":
                    continue

                rag_result = self.tool_handler.handle(tool_call = tool_call)

                tool_messages.append(
                    ToolMessage(
                        content=json.dumps(
                            rag_result,
                            ensure_ascii=False,
                        ),
                        tool_call_id=tool_call["id"],
                    )
                )

            if rag_result is None:
                return KnowledgeAgentResult(
                    status="error",
                    query=query,
                    answer="The knowledge retrieval tool was not executed.",
                )

            results = rag_result.get(
                "results",
                [],
            )

            sources = rag_result.get(
                "sources",
                [],
            )

            if not results:
                return KnowledgeAgentResult(
                    status="no_information",
                    query=query,
                    answer=None,
                    sources=[],
                )

            evidence_validation = (
                self.evidence_validation_chain.invoke(
                    {
                        "query": query,
                        "evidence": json.dumps(
                            results,
                            ensure_ascii=False,
                        ),
                    }
                )
            )

            if not evidence_validation.is_sufficient:
                return KnowledgeAgentResult(
                    status="no_information",
                    query=query,
                    answer=None,
                    sources=[],
                )

            final_response = self.answer_generation_chain.invoke(
                {
                    "query": query,
                    "evidence": json.dumps(
                        results,
                        ensure_ascii=False,
                    ),
                }
            )

            if not isinstance(final_response.content, str):
                return KnowledgeAgentResult(
                    status="error",
                    query=query,
                    answer=None,
                    sources=[],
                )

            answer = final_response.content.strip()

            if not answer:
                return KnowledgeAgentResult(
                    status="error",
                    query=query,
                    answer=None,
                    sources=[],
                )

            if answer == "INSUFFICIENT_EVIDENCE":
                return KnowledgeAgentResult(
                    status="no_information",
                    query=query,
                    answer=None,
                    sources=[],
                )

            return KnowledgeAgentResult(
                status="success",
                query=query,
                answer=answer,
                sources=sources,
            )

        except Exception:
            logger.exception(
                "An error occurred during Knowledge Agent execution."
            )

            return KnowledgeAgentResult(
                status="error",
                query=query,
                answer=None,
                sources=[],
            )
"""