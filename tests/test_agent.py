import json
import socket
import threading
import time

import pytest
import uvicorn

from agent.agent import MCPAgent
from mcp_server.config import Settings
from mcp_server.server import create_app
from nist_search.load import load
from nist_search.search import open_knowledge_base
from vendor import ConfigError, make_endpoint


@pytest.fixture
def mcp_server(vendor, library, tmp_path, monkeypatch):
    """The real MCP server on a free port, with embeddings from the fake vendor."""
    kb = tmp_path / "kb.jsonl"
    passage = {
        "id": "sp800-53r5/IA-2",
        "framework": "NIST SP 800-53 Rev 5",
        "kind": "control",
        "control_id": "IA-2",
        "name": "Identification and Authentication (Organizational Users)",
        "text": "Uniquely identify and authenticate users.",
    }
    kb.write_text(json.dumps(passage), encoding="utf-8")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    settings = Settings(
        embedding_base_url=vendor.base_url,
        embedding_api_key="embedding-key",
        kb_path=str(kb),
        mcp_port=port,
    )
    load(settings, library.app)
    kb = open_knowledge_base(settings, library.reader)
    app = create_app(settings, kb).streamable_http_app()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 15
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.05)
    assert server.started
    monkeypatch.setenv("MCP_SERVER_URL", f"http://127.0.0.1:{port}/mcp")
    vendor.requests.clear()
    yield
    server.should_exit = True
    thread.join(timeout=10)


def test_tool_call_end_to_end(vendor, mcp_server):
    arguments = json.dumps({"query": "MFA"})
    vendor.chat_replies = [
        {
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "retrieve_cyber_context", "arguments": arguments},
                }
            ]
        },
        {"content": "Turn on MFA."},
    ]
    agent = MCPAgent(make_endpoint("LLM", vendor.base_url, "chat-key", "vendor/chat-model"))
    assert agent.invoke([{"role": "user", "content": "How do I do MFA?"}]) == "Turn on MFA."

    first, embedding, second = vendor.requests
    for chat in (first, second):
        assert chat["path"] == "/v1/chat/completions"
        assert chat["key"] == "chat-key"
        assert chat["body"]["model"] == "vendor/chat-model"
    tools = {t["function"]["name"] for t in first["body"]["tools"]}
    assert {"retrieve_cyber_context", "calc_ale"} <= tools
    assert embedding["path"] == "/v1/embeddings"
    assert embedding["key"] == "embedding-key"
    tool_message = second["body"]["messages"][-1]
    assert tool_message["role"] == "tool" and tool_message["tool_call_id"] == "call_1"
    # The model is told to cite sources and is given the ID and name to cite.
    assert "cite_as" in first["body"]["messages"][0]["content"]
    content = json.dumps(tool_message["content"])
    assert "Uniquely identify and authenticate users." in content
    assert (
        "NIST SP 800-53 Rev 5 IA-2: Identification and Authentication (Organizational Users)"
        in content
    )


def test_chat_vendor_comes_from_settings(vendor, mcp_server, monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", vendor.base_url)
    monkeypatch.setenv("LLM_API_KEY", "env-key")
    monkeypatch.setenv("LLM_MODEL", "env-model")
    vendor.chat_replies = [{"content": "Hi."}]
    assert MCPAgent().invoke([{"role": "user", "content": "Hello"}]) == "Hi."
    assert vendor.requests[0]["key"] == "env-key"
    assert vendor.requests[0]["body"]["model"] == "env-model"


def test_chat_error_does_not_show_the_key(vendor, mcp_server):
    vendor.errors = [(401, "Invalid key chat-key")]
    agent = MCPAgent(make_endpoint("LLM", vendor.base_url, "chat-key", "m"))
    with pytest.raises(RuntimeError, match="Invalid key") as e:
        agent.invoke([{"role": "user", "content": "Hello"}])
    assert "chat-key" not in str(e.value)


def test_missing_settings_stop_the_agent():
    with pytest.raises(ConfigError, match="LLM_BASE_URL is not set"):
        MCPAgent()


def test_unreachable_mcp_server_is_explained(monkeypatch):
    monkeypatch.setenv("MCP_SERVER_URL", "http://127.0.0.1:9/mcp")
    with pytest.raises(ConnectionError, match="Could not reach the MCP server"):
        MCPAgent(make_endpoint("LLM", "https://vendor.example/v1", "k", "m"))
