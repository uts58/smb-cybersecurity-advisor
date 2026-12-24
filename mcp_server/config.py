import re

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from vendor import Endpoint, make_endpoint


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    # No default vendor: the URL and key must be set.
    embedding_base_url: str = ""
    embedding_api_key: SecretStr = SecretStr("")
    embedding_model: str = "Qwen/Qwen3-Embedding-8B"
    embedding_batch_size: int = Field(default=32, ge=1)
    chroma_host: str = "localhost"
    chroma_port: int = 8000
    # Empty: named after the embedding model and the content, see collection_name.
    chroma_collection: str = ""
    mcp_port: int = 8001
    kb_path: str = "data/knowledge_base.jsonl"

    def embedding_endpoint(self) -> Endpoint:
        """The install-wide embedding vendor, from the ``EMBEDDING_*`` settings."""
        return make_endpoint(
            "EMBEDDING",
            self.embedding_base_url,
            self.embedding_api_key.get_secret_value(),
            self.embedding_model,
        )

    def collection_name(self, content_version: str) -> str:
        """Each embedding model gets its own collection, because vectors from different
        models cannot be compared. So does each version of the passages, so that an
        upgrade never serves old ones."""
        if self.chroma_collection:
            return self.chroma_collection
        slug = re.sub(r"[^a-z0-9]+", "_", self.embedding_model.lower()).strip("_")
        return f"cyber_knowledge_nist_{slug}_{content_version}"
