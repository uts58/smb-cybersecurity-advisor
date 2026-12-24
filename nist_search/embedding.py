from openai import APIError, OpenAI

from vendor import Endpoint

# Qwen3 Embedding expects an instruction before each query and none before
# documents: https://huggingface.co/Qwen/Qwen3-Embedding-8B
_QWEN3_QUERY = (
    "Instruct: Given a cybersecurity question, retrieve NIST guidance and "
    "controls that answer the question\nQuery:{query}"
)


class EmbeddingError(RuntimeError):
    """The embedding vendor failed or returned something unusable."""


class EmbeddingClient:
    """Embeds text through any OpenAI-compatible embeddings endpoint."""

    def __init__(self, endpoint: Endpoint, batch_size: int = 32) -> None:
        self.model = endpoint.model
        self.base_url = endpoint.base_url
        self.batch_size = batch_size
        self._endpoint = endpoint
        self._client = OpenAI(
            base_url=endpoint.base_url,
            api_key=endpoint.api_key.get_secret_value(),
            timeout=30,
        )

    def embed_query(self, query: str) -> list[float]:
        if "qwen3-embedding" in self.model.lower():
            query = _QWEN3_QUERY.format(query=query)
        return self._embed([query], max_retries=2)[0]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        result: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):
            # Nobody is waiting on a chat reply here, so sit out rate limits. The
            # client backs off between tries and honours the Retry-After header.
            result.extend(self._embed(texts[i : i + self.batch_size], max_retries=8))
        return result

    def _embed(self, texts: list[str], max_retries: int) -> list[list[float]]:
        try:
            resp = self._client.with_options(max_retries=max_retries).embeddings.create(
                input=texts,
                model=self.model,
                # The library asks for base64 otherwise, which not every vendor supports.
                encoding_format="float",
            )
        except (APIError, ValueError) as e:  # ValueError: a reply without vectors
            raise EmbeddingError(
                f"Embedding request to {self._endpoint.base_url} (model {self.model!r}) "
                f"failed: {self._endpoint.redact(str(e))}"
            ) from None
        vectors = [e.embedding for e in sorted(resp.data, key=lambda e: e.index)]
        if len(vectors) != len(texts):
            raise EmbeddingError(
                f"Embedding vendor returned {len(vectors)} vectors for {len(texts)} texts"
            )
        return vectors
