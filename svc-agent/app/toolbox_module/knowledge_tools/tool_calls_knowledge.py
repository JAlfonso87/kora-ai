from app.toolbox_module.knowledge_tools.tool_functions_knowledge import KnowledgeTools
from app.toolbox_module.general_tools.models.input_models_general import RAGQueryRequirements

tools_rag = [
    {
        "type": "function",
        "function": {
            "name": "execute_rag_query",
            "description": """
                Busca información relevante en la base de conocimiento
                nutricional de Kora AI. Utilízala cuando el usuario
                pregunte por conceptos, evidencia, alimentos, nutrientes
                o información nutricional que requiera consultar las
                fuentes documentales. No inventes fuentes ni afirmes que
                la base contiene información que no fue recuperada.   
            """,
            "parameters": RAGQueryRequirements.model_json_schema(),
        }
    },
]

tool_specs_rag = {
    "execute_rag_query": {
        "function": KnowledgeTools().execute_rag_query,
        "params_model": RAGQueryRequirements
    },
}