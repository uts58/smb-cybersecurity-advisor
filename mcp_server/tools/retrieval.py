import asyncio
import json

from mcp.server.fastmcp import Context, FastMCP

from ..knowledge_base import KnowledgeBase


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def retrieve_cyber_context(query: str, ctx: Context) -> str:
        """Retrieve NIST controls or guidance for a given cybersecurity topic."""
        kb: KnowledgeBase = ctx.request_context.lifespan_context["kb"]
        # In a thread: the embedding call goes over the network and would
        # otherwise hold up every other client.
        results = await asyncio.to_thread(kb.retrieve, query)
        return json.dumps(results, indent=2)
