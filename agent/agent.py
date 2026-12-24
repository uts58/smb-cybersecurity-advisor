import asyncio
import threading

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler as LangfuseHandler
from openai import APIError

import prompts
from vendor import Endpoint

from .config import Settings


def build_chat_model(chat: Endpoint, temperature: float = 0.3) -> ChatOpenAI:
    return ChatOpenAI(
        model=chat.model,
        base_url=chat.base_url,
        api_key=chat.api_key,
        temperature=temperature,
        timeout=60,
        # Other vendors implement chat completions, not OpenAI's Responses API.
        use_responses_api=False,
    )


class MCPAgent:
    """LangGraph ReAct agent connected to a remote MCP HTTP server.

    ``chat`` is the chat vendor to use; without it, the ``LLM_*`` settings apply.
    """

    def __init__(self, chat: Endpoint | None = None):
        self._settings = Settings()
        self._chat = chat or self._settings.chat_endpoint()
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._thread.start()
        self._graph = None
        asyncio.run_coroutine_threadsafe(self._init(), self._loop).result(timeout=60)

    async def _init(self):
        s = self._settings
        client = MultiServerMCPClient(
            {
                "smb-cybersecurity-advisor": {
                    "url": s.mcp_server_url,
                    "transport": "streamable_http",
                }
            }
        )
        try:
            tools = await client.get_tools()
        except Exception as e:
            raise ConnectionError(
                f"Could not reach the MCP server at {s.mcp_server_url}. On its first "
                "start it loads the knowledge base before accepting connections; "
                "check its log, then try again."
            ) from e
        self._graph = create_agent(build_chat_model(self._chat), tools)

        if s.langfuse_enabled:
            Langfuse(
                public_key=s.langfuse_public_key,
                secret_key=s.langfuse_secret_key,
                host=s.langfuse_host,
            )

    def invoke(self, messages: list[dict]) -> str:
        """Synchronous entry point — safe to call from any thread."""
        future = asyncio.run_coroutine_threadsafe(self._run(messages), self._loop)
        return future.result(timeout=120)

    async def _run(self, messages: list[dict]) -> str:
        version = self._settings.prompt_version
        system_prompt = prompts.agent_system(version)
        lc_messages = [SystemMessage(content=system_prompt)]
        for m in messages:
            if m["role"] == "user":
                lc_messages.append(HumanMessage(content=m["content"]))
            elif m["role"] == "assistant":
                lc_messages.append(AIMessage(content=m["content"]))

        config = {"metadata": {"prompt_version": version}}
        if self._settings.langfuse_enabled:
            config["callbacks"] = [LangfuseHandler()]

        try:
            result = await self._graph.ainvoke({"messages": lc_messages}, config=config)
        except APIError as e:
            raise RuntimeError(
                f"Chat request to {self._chat.base_url} (model {self._chat.model!r}) "
                f"failed: {self._chat.redact(str(e))}"
            ) from None
        return result["messages"][-1].content
