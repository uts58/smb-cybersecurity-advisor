"""Connection settings for any vendor with an OpenAI-compatible API."""

from dataclasses import dataclass

from pydantic import SecretStr


class ConfigError(ValueError):
    """A setting is missing or unusable. The message names the setting."""


@dataclass(frozen=True)
class Endpoint:
    """Where to send requests, the key to send, and the model to ask for."""

    base_url: str
    api_key: SecretStr  # prints as ********** in logs and tracebacks
    model: str

    def redact(self, text: str) -> str:
        """Remove the key from text, in case a vendor echoes it in an error."""
        return text.replace(self.api_key.get_secret_value(), "[key hidden]")


def make_endpoint(prefix: str, base_url: str, api_key: str, model: str) -> Endpoint:
    """Check the three values and name the bad setting, e.g. ``LLM_API_KEY``."""
    base_url, api_key, model = base_url.strip(), api_key.strip(), model.strip()
    for name, value in (("BASE_URL", base_url), ("API_KEY", api_key), ("MODEL", model)):
        if not value:
            raise ConfigError(
                f"{prefix}_{name} is not set. Add it to .env or your environment "
                "(see .env.example)."
            )
    if not base_url.startswith(("http://", "https://")):
        raise ConfigError(f"{prefix}_BASE_URL must start with http:// or https://")
    # HTTP libraries quote an illegal header value, key included, in their errors.
    if not (api_key.isascii() and api_key.isprintable()) or " " in api_key:
        raise ConfigError(f"{prefix}_API_KEY contains spaces or unexpected characters")
    return Endpoint(base_url.rstrip("/"), SecretStr(api_key), model)
