
import logging
import os
import random
import time

import voyageai
from voyageai.error import RateLimitError

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    DEFAULT_MODEL = "voyage-4"
    DEFAULT_DIMENSIONS = 1024
    MAX_RETRIES = 5
    INITIAL_RETRY_DELAY = 2
    MAX_RETRY_DELAY = 60

    def __init__(self):
        self.api_key = os.getenv("VOYAGE_API_KEY")
        self.model_name = os.getenv("VOYAGE_MODEL", self.DEFAULT_MODEL)
        self.dimensions = int(os.getenv("VOYAGE_EMBEDDING_DIMENSIONS", self.DEFAULT_DIMENSIONS))

        if not self.api_key:
            raise RuntimeError("VOYAGE_API_KEY environment variable is not configured")

        self.client = voyageai.Client(api_key=self.api_key, max_retries=0, timeout=30)

        logger.info("Voyage AI client initialized. Model: %s, Dimensions: %s", self.model_name, self.dimensions)

    def generate(self, text: str, input_type: str = "query") -> list[float]:
        if not isinstance(text, str):
            raise TypeError("Text must be a string")

        if not text.strip():
            raise ValueError("Text cannot be empty")

        if input_type not in ("query", "document"):
            raise ValueError("input_type must be 'query' or 'document'")

        for attempt in range(self.MAX_RETRIES + 1):
            try:
                response = self.client.embed(
                    texts=[text],
                    model=self.model_name,
                    input_type=input_type,
                    output_dimension=self.dimensions
                )

                embedding = response.embeddings[0]

                if len(embedding) != self.dimensions:
                    raise RuntimeError("Voyage AI returned an unexpected embedding dimension")

                return [float(value) for value in embedding]

            except RateLimitError:
                if attempt == self.MAX_RETRIES:
                    logger.exception("Voyage AI rate limit exceeded after all retries")
                    raise

                delay = min(self.INITIAL_RETRY_DELAY * (2 ** attempt), self.MAX_RETRY_DELAY)
                delay += random.uniform(0, 1)

                logger.warning(
                    "Voyage AI rate limit reached. Retrying in %.2f seconds (attempt %s/%s)",
                    delay,
                    attempt + 1,
                    self.MAX_RETRIES
                )

                time.sleep(delay)

        raise RuntimeError("Unable to generate embedding")
