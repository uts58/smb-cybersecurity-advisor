import sys

import uvicorn

from vendor import ConfigError

from .config import Settings
from .main import create_app


def main() -> None:
    settings = Settings()
    try:
        app = create_app(settings)
    except ConfigError as e:
        sys.exit(f"API not started: {e}")
    uvicorn.run(app, host=settings.api_host, port=settings.api_port)


if __name__ == "__main__":
    main()
