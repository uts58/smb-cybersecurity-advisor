from urllib.parse import urlsplit

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from vendor import Endpoint, make_endpoint

GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def is_groq(base_url: str) -> bool:
    return urlsplit(base_url.strip()).hostname == "api.groq.com"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    mcp_server_url: str = "http://localhost:8001/mcp"
    llm_base_url: str = GROQ_BASE_URL
    llm_api_key: SecretStr = SecretStr("")
    llm_model: str = "openai/gpt-oss-120b"
    # Older installs only have this one. See chat_endpoint().
    groq_api_key: SecretStr = SecretStr("")
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3000"
    prompt_version: str = "v1"

    @property
    def langfuse_enabled(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)

    def chat_endpoint(self) -> Endpoint:
        """The install-wide chat vendor, from the ``LLM_*`` settings."""
        key = self.llm_api_key.get_secret_value()
        # Only for Groq, so that a Groq key is never sent to another vendor.
        if not key.strip() and is_groq(self.llm_base_url):
            key = self.groq_api_key.get_secret_value()
        return make_endpoint("LLM", self.llm_base_url, key, self.llm_model)
