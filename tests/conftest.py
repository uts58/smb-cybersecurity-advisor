import sys
from pathlib import Path

import chromadb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.config import Settings as AgentSettings
from mcp_server.config import Settings as KBSettings
from tests.fake_vendor import fake_vendor


@pytest.fixture(autouse=True)
def no_real_settings(monkeypatch):
    """Keep a developer's own .env and shell variables out of the tests."""
    for cls in (AgentSettings, KBSettings):
        monkeypatch.setitem(cls.model_config, "env_file", None)
        for name in cls.model_fields:
            monkeypatch.delenv(name.upper(), raising=False)
    for name in ("BASE_URL", "API_KEY", "MODEL"):
        monkeypatch.delenv(f"JUDGE_LLM_{name}", raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")


@pytest.fixture
def vendor():
    with fake_vendor() as v:
        yield v


@pytest.fixture
def chroma(monkeypatch, tmp_path):
    """An in-process ChromaDB in place of the server."""
    client = chromadb.PersistentClient(str(tmp_path / "chroma"))
    monkeypatch.setattr("mcp_server.knowledge_base._connect_chroma", lambda s: client)
    return client
