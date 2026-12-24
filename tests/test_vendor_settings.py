import pytest

from agent.config import GROQ_BASE_URL, Settings as AgentSettings
from mcp_server.config import Settings as KBSettings
from vendor import ConfigError, make_endpoint


def test_chat_defaults_to_groq(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "k")
    chat = AgentSettings().chat_endpoint()
    assert (chat.base_url, chat.model) == (GROQ_BASE_URL, "openai/gpt-oss-120b")


def test_groq_api_key_still_works(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "old")
    monkeypatch.setenv("LLM_API_KEY", "")  # as copied from .env.example
    assert AgentSettings().chat_endpoint().api_key.get_secret_value() == "old"
    monkeypatch.setenv("LLM_API_KEY", "new")
    assert AgentSettings().chat_endpoint().api_key.get_secret_value() == "new"


def test_groq_api_key_is_not_sent_to_another_vendor(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "old")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.groq.com.example.com/v1")
    with pytest.raises(ConfigError, match="LLM_API_KEY is not set"):
        AgentSettings().chat_endpoint()


@pytest.mark.parametrize("missing", ["EMBEDDING_BASE_URL", "EMBEDDING_API_KEY"])
def test_missing_embedding_setting_is_named(monkeypatch, missing):
    for name in {"EMBEDDING_BASE_URL", "EMBEDDING_API_KEY"} - {missing}:
        monkeypatch.setenv(name, "https://vendor.example/v1")
    with pytest.raises(ConfigError, match=f"{missing} is not set"):
        KBSettings().embedding_endpoint()


@pytest.mark.parametrize("key", ["secret\nkey", "secret key", "secret\u2013key"])
def test_bad_key_is_rejected_without_printing_it(key):
    with pytest.raises(ConfigError, match="LLM_API_KEY") as e:
        make_endpoint("LLM", "https://x/v1", key, "m")
    assert "secret" not in str(e.value)


def test_bad_url_is_rejected():
    with pytest.raises(ConfigError, match="LLM_BASE_URL"):
        make_endpoint("LLM", "api.example.com/v1", "k", "m")


def test_keys_do_not_show_when_printed(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "hunter2")
    monkeypatch.setenv("GROQ_API_KEY", "hunter2")
    settings = AgentSettings()
    assert "hunter2" not in repr(settings) + repr(settings.chat_endpoint())


def test_each_embedding_model_gets_its_own_collection():
    default = KBSettings().collection_name
    assert default == "cyber_knowledge_nist_qwen_qwen3_embedding_8b"
    assert KBSettings(embedding_model="other").collection_name != default
    assert KBSettings(chroma_collection="mine").collection_name == "mine"
