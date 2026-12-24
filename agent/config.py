from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from vendor import Endpoint, make_endpoint


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    mcp_server_url: str = "http://localhost:8001/mcp"
    # No default vendor: all three must be set.
    llm_base_url: str = ""
    llm_api_key: SecretStr = SecretStr("")
    llm_model: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3000"
    prompt_version: str = "v1"

    @property
    def langfuse_enabled(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)

    def chat_endpoint(self) -> Endpoint:
        """The install-wide chat vendor, from the ``LLM_*`` settings."""
        return make_endpoint(
            "LLM", self.llm_base_url, self.llm_api_key.get_secret_value(), self.llm_model
        )
