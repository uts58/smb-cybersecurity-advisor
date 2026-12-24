import sys

from vendor import ConfigError

from .config import Settings
from .knowledge_base import KnowledgeBaseError, init_knowledge_base
from .server import create_app


def main() -> None:
    settings = Settings()
    # Load before listening: the port only opens once searches will work, so a slow
    # first load does not use up a client's connection timeout.
    try:
        kb = init_knowledge_base(settings)
    except (ConfigError, KnowledgeBaseError, ConnectionError) as e:
        sys.exit(f"MCP server not started: {e}")
    create_app(settings, kb).run(transport="streamable-http")


if __name__ == "__main__":
    main()
