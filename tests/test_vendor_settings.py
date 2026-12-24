import pytest

from agent.config import Settings as AgentSettings
from mcp_server.config import Settings as KBSettings
from vendor import ConfigError, make_endpoint


def test_there_is_no_default_chat_vendor():
    s = AgentSettings()
    assert (s.llm_base_url, s.llm_api_key.get_secret_value(), s.llm_model) == ("", "", "")


@pytest.mark.parametrize("missing", ["LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"])
def test_missing_chat_setting_is_named(monkeypatch, missing):
    for name in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        # Empty, as copied from .env.example.
        monkeypatch.setenv(name, "" if name == missing else "https://vendor.example/v1")
    with pytest.raises(ConfigError, match=f"^{missing} is not set"):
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
    monkeypatch.setenv("LLM_BASE_URL", "https://vendor.example/v1")
    monkeypatch.setenv("LLM_MODEL", "m")
    settings = AgentSettings()
    assert "hunter2" not in repr(settings) + repr(settings.chat_endpoint())


def test_each_embedding_model_gets_its_own_collection():
    default = KBSettings().collection_name("v1")
    assert default == "cyber_knowledge_nist_qwen_qwen3_embedding_8b_v1"
    assert KBSettings(embedding_model="other").collection_name("v1") != default
    assert KBSettings().collection_name("v2") != default
    assert KBSettings(chroma_collection="mine").collection_name("v1") == "mine"
