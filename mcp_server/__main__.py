import sys

from nist_search.search import KnowledgeBaseError
from vendor import ConfigError

from .config import Settings
from .database import connect
from .server import create_app


def main() -> None:
    settings = Settings()
    try:
        kb = connect(settings)
    except (ConfigError, KnowledgeBaseError) as e:
        sys.exit(f"MCP server not started: {e}")
    create_app(settings, kb).run(transport="streamable-http")


if __name__ == "__main__":
    main()
