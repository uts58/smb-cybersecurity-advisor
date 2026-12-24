import os
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.config import Settings as AgentSettings
from api.config import Settings as DatabaseSettings
from mcp_server.config import Settings as KBSettings
from tests.fake_vendor import fake_vendor
from tests.test_api import PASSWORDS, settings_for

# The MCP server's login, as Compose was started with.
_READER = KBSettings(_env_file=None)


@pytest.fixture(autouse=True)
def no_real_settings(monkeypatch):
    """Keep a developer's own .env and shell variables out of the tests."""
    for cls in (AgentSettings, KBSettings, DatabaseSettings):
        monkeypatch.setitem(cls.model_config, "env_file", None)
        for name in cls.model_fields:
            monkeypatch.delenv(name.upper(), raising=False)
    for name in ("BASE_URL", "API_KEY", "MODEL"):
        monkeypatch.delenv(f"JUDGE_LLM_{name}", raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")


@pytest.fixture
def vendor():
    with fake_vendor() as v:
        yield v


@dataclass
class Library:
    """An empty passages table in a schema of its own, as each login sees it."""

    app: Engine
    reader: Engine
    empty: Engine  # the app's login, in a place without any of our tables
    reader_login: DatabaseSettings
    schema: str


@pytest.fixture
def library():
    if not PASSWORDS["app"]:
        message = "APP_DB_PASSWORD is not set"
        # In CI a skip would hide that nothing was tested.
        pytest.fail(message) if os.environ.get("CI") else pytest.skip(message)

    schema = f"test_{uuid.uuid4().hex}"
    app_login = settings_for("app")
    reader_login = settings_for(
        "app", app_db_user=_READER.mcp_db_user, app_db_password=_READER.mcp_db_password
    )

    def engine(login, search_path):
        return create_engine(
            login.database_url(),
            connect_args={"options": f"-c search_path={search_path}"},
            hide_parameters=True,
        )

    # Without "public", or Alembic would find the real app's version table there.
    owner = engine(app_login, schema)
    app = engine(app_login, f"{schema},public")
    reader = engine(reader_login, f"{schema},public")
    empty = engine(app_login, "pg_catalog")
    config = Config(str(Path(__file__).parents[1] / "api" / "alembic.ini"))
    with owner.connect() as db:
        db.execute(text(f"CREATE SCHEMA {schema}"))
        # The real tables are in "public", which every login may look into.
        db.execute(text(f"GRANT USAGE ON SCHEMA {schema} TO PUBLIC"))
        db.commit()
    try:
        with owner.connect() as db:
            config.attributes["connection"] = db
            command.upgrade(config, "head")
            db.commit()
        yield Library(app, reader, empty, reader_login, schema)
    finally:
        with owner.connect() as db:
            db.execute(text(f"DROP SCHEMA {schema} CASCADE"))
            db.commit()
        for e in (owner, app, reader, empty):
            e.dispose()
