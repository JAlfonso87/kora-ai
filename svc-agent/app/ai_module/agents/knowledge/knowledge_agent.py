import json
import logging

from langchain_core.messages import ToolMessage

from app.ai_module.agents.knowledge.models import (
    KnowledgeAgentResult
)
from app.ai_module.agents.knowledge.preloader import (
    KnowledgeModelPreloader
)
from app.toolbox_module.tool_handler import handle_tool_call


logger = logging.getLogger(__name__)
class KnowledgeAgent:
    def __init__(self):
        preloader = KnowledgeModelPreloader()

        self.model = preloader.chain

        self.evidence_validation_chain = (
            preloader.evidence_validator_chain
        )

        self.answer_generation_chain = (
            preloader.answer_generation_chain
        )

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

                rag_result = handle_tool_call(
                    tool_call=tool_call,
                    context=None,
                )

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