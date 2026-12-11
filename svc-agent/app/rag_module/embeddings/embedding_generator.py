
import logging
import os

import voyageai


logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    DEFAULT_MODEL = "voyage-4"
    DEFAULT_DIMENSIONS = 1024

    def __init__(self):
        self.api_key = os.getenv("VOYAGE_API_KEY")
        self.model_name = os.getenv(
            "VOYAGE_MODEL",
            self.DEFAULT_MODEL
        )
        self.dimensions = int(
            os.getenv(
                "VOYAGE_EMBEDDING_DIMENSIONS",
                self.DEFAULT_DIMENSIONS
            )
        )

        if not self.api_key:
            raise RuntimeError(
                "VOYAGE_API_KEY environment variable is not configured"
            )

        self.client = voyageai.Client(
            api_key=self.api_key,
            max_retries=3,
            timeout=30
        )

        logger.info(
            "Voyage AI client initialized. Model: %s, Dimensions: %s",
            self.model_name,
            self.dimensions
        )

    def generate(
        self,
        text: str,
        input_type: str = "query"
    ) -> list[float]:

        if not isinstance(text, str):
            raise TypeError("Text must be a string")

        if not text.strip():
            raise ValueError("Text cannot be empty")

        if input_type not in ("query", "document"):
            raise ValueError(
                "input_type must be 'query' or 'document'"
            )

        response = self.client.embed(
            texts=[text],
            model=self.model_name,
            input_type=input_type,
            output_dimension=self.dimensions
        )

        embedding = response.embeddings[0]

        if len(embedding) != self.dimensions:
            raise RuntimeError(
                "Voyage AI returned an unexpected embedding dimension"
            )

        return [float(value) for value in embedding]
