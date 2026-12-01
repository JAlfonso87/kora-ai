import os

from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder
)
from langchain_groq import ChatGroq

from app.ai_module.agents.knowledge.prompt import (
    SYSTEM_PROMPT,
    EVIDENCE_VALIDATION_PROMPT,
    ANSWER_GENERATION_PROMPT
)
from app.ai_module.agents.knowledge.models import (
    KnowledgeEvidenceValidation
)
from app.toolbox_module.rag_tools.tool_calls_rag import tools_rag

PROMPT_TEMPLATE = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", "{query}"),
        MessagesPlaceholder(
            variable_name="tool_messages",
            optional=True
        ),
    ]
)

EVIDENCE_VALIDATION_TEMPLATE = ChatPromptTemplate.from_messages(
    [
        ("system", EVIDENCE_VALIDATION_PROMPT),
        (
            "human",
            "Original query:\n{query}\n\n"
            "Retrieved documentary evidence:\n{evidence}",
        ),
    ]
)

ANSWER_GENERATION_TEMPLATE = ChatPromptTemplate.from_messages(
    [
        ("system", ANSWER_GENERATION_PROMPT),
        (
            "human",
            "Original query:\n{query}\n\n"
            "Validated documentary evidence:\n{evidence}",
        ),
    ]
)

class KnowledgeModelPreloader:
    def __init__(self):
        self.provider = ChatGroq(
            api_key=os.getenv("LLM_API_KEY"),
            model=os.getenv("LLM_MODEL"),
            temperature=0.0,
            max_tokens=512,
        )

        self.provider_with_tools = (
            self.provider.bind_tools(
                tools_rag,
                tool_choice="rag_query",
            )
        )

        self.template = PROMPT_TEMPLATE

        self.chain = (
            self.template | self.provider_with_tools
        )

        self.evidence_validator = (
            self.provider.with_structured_output(
                KnowledgeEvidenceValidation
            )
        )

        self.evidence_validator_chain = (
            EVIDENCE_VALIDATION_TEMPLATE | self.evidence_validator
        )

        self.answer_generation_chain = (
            ANSWER_GENERATION_TEMPLATE | self.provider
        )