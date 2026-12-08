from app.rag_module.database.search_document import SearchDocument
from app.rag_module.embeddings.embedding_generator import EmbeddingGenerator
from app.toolbox_module.general_tools.models.input_models_general import RAGQueryRequirements

class KnowledgeTools:
    def __init__(
        self,
        limit: int = 5,
        min_similarity: float = 0.60
    ):
        self.embedding_generator = EmbeddingGenerator()
        self.search_document = SearchDocument()
        self.limit = limit
        self.min_similarity = min_similarity

    def execute_rag_query(self, query: str) -> dict:
        params = RAGQueryRequirements(query=query)

        embedded_query = self.embedding_generator.generate(params.query)
        results = self.search_document.search(
            embedded_query,
            limit=self.limit,
            min_similarity=self.min_similarity
        )

        sources = [
            {
                "document_id": result["document_id"],
                "document_name": result["document_name"],
                "source": result["source"],
                "chunk_number": result["chunk_number"]
            }
            for result in results
        ]

        payload = {
            "action": "EXECUTED_RAG_QUERY",
            "content": {
                "query": params.query,
                "results": results,
                "sources": sources
            }
        }

        print(f"\nfunction: 'rag_query'")
        print(f"returning: {payload}")

        return payload
