import os

from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder
)
from langchain_groq import ChatGroq

from app.ai_module.agents.knowledge.prompt import SYSTEM_PROMPT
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

class KnowledgeModelPreloader:
    def __init__(self):
        self.provider = ChatGroq(
            api_key=os.getenv("LLM_API_KEY"),
            model=os.getenv("LLM_MODEL"),
        )

        self.provider_with_tools = (
            self.provider.bind_tools(tools_rag)
        )

        self.template = PROMPT_TEMPLATE

        self.chain = (
            self.template | self.provider_with_tools
        )