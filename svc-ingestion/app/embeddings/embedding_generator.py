import logging
import os

import voyageai


logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    DEFAULT_MODEL = "voyage-4"
    DEFAULT_DIMENSIONS = 1024
    BATCH_SIZE = 100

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

    def _embed(self, texts: list[str], input_type: str) -> list[list[float]]:
        if input_type not in ("query", "document"):
            raise ValueError(
                "input_type must be 'query' or 'document'"
            )

        response = self.client.embed(
            texts=texts,
            model=self.model_name,
            input_type=input_type,
            output_dimension=self.dimensions
        )

        embeddings = response.embeddings

        if len(embeddings) != len(texts):
            raise RuntimeError(
                "Voyage AI returned an unexpected number of embeddings"
            )

        result = []

        for embedding in embeddings:
            if len(embedding) != self.dimensions:
                raise RuntimeError(
                    "Voyage AI returned an unexpected embedding dimension"
                )

            result.append([float(value) for value in embedding])

        return result

    def generate(
        self,
        text: str,
        input_type: str = "query"
    ) -> list[float]:

        if not isinstance(text, str):
            raise TypeError("Text must be a string")

        if not text.strip():
            raise ValueError("Text cannot be empty")

        return self._embed([text], input_type)[0]

    def generate_batch(
        self,
        texts: list[str],
        input_type: str = "document"
    ) -> list[list[float]]:

        if not isinstance(texts, list):
            raise TypeError("Texts must be a list")

        if not texts:
            return []

        if any(
            not isinstance(text, str) or not text.strip()
            for text in texts
        ):
            raise ValueError(
                "Texts must contain non-empty strings"
            )

        embeddings = []

        for start in range(0, len(texts), self.BATCH_SIZE):
            batch = texts[start:start + self.BATCH_SIZE]

            batch_embeddings = self._embed(
                batch,
                input_type
            )

            embeddings.extend(batch_embeddings)

        return embeddings
