
import logging
import os
import random
import threading
import time

from collections import deque

import voyageai
from voyageai.error import RateLimitError


logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    DEFAULT_MODEL = "voyage-4"
    DEFAULT_DIMENSIONS = 1024
    BATCH_SIZE = 100
    MAX_RETRIES = 5
    INITIAL_RETRY_DELAY = 2
    MAX_RETRY_DELAY = 60
    WINDOW_SECONDS = 60
    TOKEN_OVERHEAD = 8

    def __init__(self):
        self.api_key = os.getenv("VOYAGE_API_KEY")
        self.model_name = os.getenv("VOYAGE_MODEL", self.DEFAULT_MODEL)
        self.dimensions = int(os.getenv("VOYAGE_EMBEDDING_DIMENSIONS", self.DEFAULT_DIMENSIONS))

        self.rpm_limit = int(os.getenv("VOYAGE_RPM_LIMIT", 3))
        self.tpm_limit = int(os.getenv("VOYAGE_TPM_LIMIT", 10000))
        self.token_reserve = float(os.getenv("VOYAGE_TPM_RESERVE", 0.8))
        self.max_batch_tokens = int(self.tpm_limit * self.token_reserve)

        if not self.api_key:
            raise RuntimeError("VOYAGE_API_KEY environment variable is not configured")

        if self.rpm_limit <= 0 or self.tpm_limit <= 0:
            raise ValueError("Voyage rate limits must be positive")

        if not 0 < self.token_reserve <= 1:
            raise ValueError("VOYAGE_TPM_RESERVE must be between 0 and 1")

        if self.dimensions <= 0 or self.max_batch_tokens <= 0:
            raise ValueError("Embedding dimensions and batch token limit must be positive")

        self.client = voyageai.Client(
            api_key=self.api_key,
            max_retries=0,
            timeout=30
        )

        self._request_history = deque()
        self._rate_limit_lock = threading.Lock()

        logger.info(
            "Voyage AI initialized. Model: %s | Dimensions: %s | RPM: %s | TPM: %s | Batch tokens: %s",
            self.model_name,
            self.dimensions,
            self.rpm_limit,
            self.tpm_limit,
            self.max_batch_tokens
        )

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        # UTF-8 bytes provide a conservative approximation, not an exact tokenizer count.
        return len(text.encode("utf-8")) + EmbeddingGenerator.TOKEN_OVERHEAD

    def _wait_for_capacity(self, tokens: int) -> None:
        if tokens > self.max_batch_tokens:
            raise ValueError(
                f"Batch requires approximately {tokens} tokens, "
                f"exceeding the configured limit of {self.max_batch_tokens}"
            )

        with self._rate_limit_lock:
            while True:
                now = time.monotonic()

                while (
                    self._request_history
                    and now - self._request_history[0][0] >= self.WINDOW_SECONDS
                ):
                    self._request_history.popleft()

                rpm_wait = 0.0
                token_wait = 0.0

                if len(self._request_history) >= self.rpm_limit:
                    rpm_wait = (
                        self._request_history[0][0]
                        + self.WINDOW_SECONDS
                        - now
                    )

                used_tokens = sum(
                    amount for _, amount in self._request_history
                )

                if used_tokens + tokens > self.max_batch_tokens:
                    remaining_tokens = used_tokens

                    for timestamp, amount in self._request_history:
                        remaining_tokens -= amount

                        if remaining_tokens + tokens <= self.max_batch_tokens:
                            token_wait = max(
                                0.0,
                                timestamp + self.WINDOW_SECONDS - now
                            )
                            break

                wait_time = max(rpm_wait, token_wait)

                if wait_time <= 0:
                    self._request_history.append((now, tokens))
                    return

                logger.info(
                    "Voyage rate limiter: waiting %.2f seconds | "
                    "RPM: %s/%s | Estimated TPM: %s/%s",
                    wait_time,
                    len(self._request_history),
                    self.rpm_limit,
                    used_tokens,
                    self.max_batch_tokens
                )

                time.sleep(wait_time + 0.05)

    def _embed(self, texts: list[str], input_type: str) -> list[list[float]]:
        if input_type not in ("query", "document"):
            raise ValueError("input_type must be 'query' or 'document'")

        if not texts:
            return []

        estimated_tokens = sum(
            self._estimate_tokens(text) for text in texts
        )

        for attempt in range(self.MAX_RETRIES + 1):
            self._wait_for_capacity(estimated_tokens)

            try:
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

            except RateLimitError:
                if attempt >= self.MAX_RETRIES:
                    logger.exception(
                        "Voyage AI rate limit exceeded after all retries"
                    )
                    raise

                delay = min(
                    self.INITIAL_RETRY_DELAY * (2 ** attempt),
                    self.MAX_RETRY_DELAY
                ) + random.uniform(0, 1)

                logger.warning(
                    "Voyage API returned 429. Retrying in %.2f seconds "
                    "(attempt %s/%s)",
                    delay,
                    attempt + 1,
                    self.MAX_RETRIES
                )

                time.sleep(delay)

        raise RuntimeError("Unable to generate embeddings")

    def generate(self, text: str, input_type: str = "query") -> list[float]:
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

        if input_type not in ("query", "document"):
            raise ValueError("input_type must be 'query' or 'document'")

        if not texts:
            return []

        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("Texts must contain non-empty strings")

        batches = []
        current_batch = []
        current_tokens = 0

        for text in texts:
            text_tokens = self._estimate_tokens(text)

            if text_tokens > self.max_batch_tokens:
                raise ValueError(
                    f"A text requires approximately {text_tokens} tokens, "
                    f"exceeding the batch limit of {self.max_batch_tokens}. "
                    "Reduce the document chunk size."
                )

            if current_batch and (
                len(current_batch) >= self.BATCH_SIZE
                or current_tokens + text_tokens > self.max_batch_tokens
            ):
                batches.append(current_batch)
                current_batch = []
                current_tokens = 0

            current_batch.append(text)
            current_tokens += text_tokens

        if current_batch:
            batches.append(current_batch)

        embeddings = []

        logger.info(
            "Generating %s embeddings in %s batches",
            len(texts),
            len(batches)
        )

        for index, batch in enumerate(batches, start=1):
            logger.info(
                "Processing embedding batch %s/%s (%s texts)",
                index,
                len(batches),
                len(batch)
            )

            embeddings.extend(self._embed(batch, input_type))

        return embeddings
