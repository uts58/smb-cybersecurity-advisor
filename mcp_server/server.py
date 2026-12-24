from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp.server.fastmcp import FastMCP

from nist_search.search import KnowledgeBase

from .config import Settings
from .tools import calculators, retrieval


def create_app(settings: Settings, kb: KnowledgeBase) -> FastMCP:
    """Build the server around an open knowledge base.

    FastMCP enters the lifespan once per client session, not once per process, so
    the knowledge base is opened before this.
    """

    @asynccontextmanager
    async def _lifespan(server: FastMCP) -> AsyncIterator[dict]:
        yield {"kb": kb}

    app = FastMCP(
        "smb-cybersecurity-advisor",
        host="0.0.0.0",
        port=settings.mcp_port,
        lifespan=_lifespan,
    )
    calculators.register(app)
    retrieval.register(app)
    return app
