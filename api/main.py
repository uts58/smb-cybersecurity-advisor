import logging

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .config import Settings
from .database import make_engine
from .errors import add_error_handlers

logger = logging.getLogger("uvicorn.error")


def create_app(settings: Settings) -> FastAPI:
    engine = make_engine(settings)
    app = FastAPI(title="Cybersecurity Advisor API")
    add_error_handlers(app)

    @app.get("/health")
    def health() -> dict[str, str]:
        """Passes only if the app database answers a query."""
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError as e:
            logger.error("Health check: the database is not available: %s", e)
            raise HTTPException(503, "The database is not available.") from None
        return {"status": "ok"}

    return app
