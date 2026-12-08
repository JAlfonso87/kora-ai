from fastmcp import FastMCP

from app.toolbox_module.knowledge_tools.tool_functions_knowledge import KnowledgeTools

mcp = FastMCP("Knowledge Tools Server")

knowledge_tools = KnowledgeTools()

mcp.tool(knowledge_tools.execute_rag_query)

if __name__ == "__main__":
    mcp.run(
        transport = "http",
        host = "0.0.0.0",
        port = 8012
    )