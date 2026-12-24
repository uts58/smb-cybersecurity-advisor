from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp.server.fastmcp import FastMCP

from .config import Settings
from .knowledge_base import KnowledgeBase
from .tools import calculators, retrieval


def create_app(settings: Settings, kb: KnowledgeBase) -> FastMCP:
    """Build the server around a loaded knowledge base.

    FastMCP enters the lifespan once per client session, not once per process, so
    the loading must happen before this.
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
