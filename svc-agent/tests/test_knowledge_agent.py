import unittest

from unittest.mock import patch
from langchain_core.messages import AIMessage

from app.ai_module.agents.knowledge import knowledge_agent
from app.ai_module.agents.knowledge.knowledge_agent import (
    KnowledgeAgent,
)
from app.rag_module.database.connection_pool import pool


class TestKnowledgeAgent(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.agent = KnowledgeAgent()

    def execute_query(self, query):
        retrieved_counts = []

        original_handler = knowledge_agent.handle_tool_call

        def track_retrieval(*args, **kwargs):
            result = original_handler(*args, **kwargs)

            retrieved_counts.append(
                len(result["results"])
            )

            return result

        with patch.object(
            knowledge_agent,
            "handle_tool_call",
            side_effect=track_retrieval,
        ):
            result = self.agent.generate_response(query)

        print(result.model_dump_json(indent=2))
        print("Retrieved chunks:", retrieved_counts)

        return result, retrieved_counts

    def test_01_available_information(self):
        query = (
            "¿Qué alimentos incluye una "
            "alimentación saludable?"
        )

        result, counts = self.execute_query(query)

        self.assertEqual(result.status, "success")
        self.assertTrue(result.answer)
        self.assertTrue(result.sources)
        self.assertTrue(any(count > 0 for count in counts))

    def test_02_no_retrieved_information(self):
        query = (
            "¿Cuál es la estructura molecular "
            "de la vitamina B12?"
        )

        result, counts = self.execute_query(query)

        self.assertEqual(result.status, "no_information")
        self.assertIsNone(result.answer)
        self.assertEqual(result.sources, [])
        self.assertTrue(counts)
        self.assertTrue(all(count == 0 for count in counts))

    def test_03_insufficient_evidence(self):
        query = (
            "¿Cuántos gramos de frutas y verduras "
            "se deben consumir diariamente para "
            "mantener una alimentación saludable?"
        )

        result, counts = self.execute_query(query)

        self.assertEqual(result.status, "no_information")
        self.assertIsNone(result.answer)
        self.assertEqual(result.sources, [])
        self.assertTrue(counts)
        self.assertGreater(counts[-1], 0)

    def test_04_unrelated_query(self):
        query = (
            "Según la base de conocimiento de Kora AI, "
            "¿cuál es la capital de Islandia?"
        )

        result, counts = self.execute_query(query)

        self.assertEqual(result.status, "no_information")
        self.assertIsNone(result.answer)
        self.assertEqual(result.sources, [])
        self.assertTrue(counts)

    def test_05_empty_query(self):
        result = self.agent.generate_response("   ")

        self.assertEqual(result.status, "error")
        self.assertEqual(result.query, "")
        self.assertEqual(result.sources, [])

    def test_06_rag_omission(self):
        with patch.object(self.agent, "model") as model:
            model.invoke.return_value = AIMessage(
                content="Unsupported nutritional answer."
            )

            result = self.agent.generate_response(
                "What is dietary fiber?"
            )

        self.assertEqual(result.status, "error")
        self.assertIsNone(result.answer)
        self.assertEqual(result.sources, [])


if __name__ == "__main__":
    try:
        unittest.main()
    finally:
        pool.close()