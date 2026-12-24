import asyncio
import json

from mcp.server.fastmcp import Context, FastMCP

from nist_search.passages import citation
from nist_search.search import KnowledgeBase


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def retrieve_cyber_context(query: str, ctx: Context) -> str:
        """Search NIST CSF 2.0 and NIST SP 800-53 for a cybersecurity topic.

        Returns the closest passages, which may not all be relevant. Each has a
        "cite_as" field: the control ID and name, or the document section, to cite.
        """
        kb: KnowledgeBase = ctx.request_context.lifespan_context["kb"]
        # In a thread: the embedding call goes over the network and would
        # otherwise hold up every other client.
        results = await asyncio.to_thread(kb.retrieve, query)
        cited = [{"cite_as": citation(r), **r} for r in results]
        return json.dumps(cited, indent=2, ensure_ascii=False)
