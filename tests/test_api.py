"""Database and API tests. They need the Compose PostgreSQL and its two passwords.

Tables are created in a temporary schema, so an existing app database is not changed.
"""

import os
import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import OperationalError

from api.config import Settings
from api.main import create_app
from vendor import ConfigError

# The names and passwords Compose was started with, and the port it published.
PORT = int(os.environ.get("POSTGRES_PORT") or 5442)
NAMES = {
    "app": os.environ.get("APP_DB_NAME") or "app",
    "keycloak": os.environ.get("KEYCLOAK_DB_NAME") or "keycloak",
}
USERS = {
    "app": os.environ.get("APP_DB_USER") or "app",
    "keycloak": os.environ.get("KEYCLOAK_DB_USER") or "keycloak",
}
PASSWORDS = {
    "app": os.environ.get("APP_DB_PASSWORD"),
    "keycloak": os.environ.get("KEYCLOAK_DB_PASSWORD"),
}


@pytest.fixture(autouse=True)
def no_real_api_settings(monkeypatch):
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)


@pytest.fixture
def database():
    if not all(PASSWORDS.values()):
        message = "APP_DB_PASSWORD and KEYCLOAK_DB_PASSWORD are not set"
        # In CI a skip would hide that nothing was tested.
        pytest.fail(message) if os.environ.get("CI") else pytest.skip(message)


def settings_for(role: str, database: str | None = None, **changes) -> Settings:
    values = {
        "app_db_host": "127.0.0.1",
        "app_db_port": PORT,
        "app_db_user": USERS[role],
        "app_db_name": database or NAMES[role],
        "app_db_password": PASSWORDS[role],
    }
    return Settings(**(values | changes))


def connect(role: str, database: str | None = None, **connect_args):
    url = settings_for(role, database).database_url()
    return create_engine(url, connect_args=connect_args).connect()


def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings), raise_server_exceptions=False)


@pytest.mark.parametrize("role", ["app", "keycloak"])
def test_role_reaches_only_its_own_database(database, role):
    with connect(role) as connection:
        assert connection.scalar(text("SELECT current_database()")) == NAMES[role]

    other = NAMES["keycloak" if role == "app" else "app"]
    for refused in (other, "postgres", "template1"):
        with pytest.raises(OperationalError, match="permission denied for database"):
            connect(role, refused)


@pytest.mark.parametrize("role", ["app", "keycloak"])
def test_role_has_no_server_wide_rights(database, role):
    query = text(
        "SELECT rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls"
        " FROM pg_roles WHERE rolname = current_user"
    )
    with connect(role) as connection:
        assert connection.scalar(query) is False


def test_app_database_searches_vectors_of_our_size(database):
    with connect("app") as connection:
        connection.execute(text("CREATE TEMP TABLE passages (id int, embedding vector(4096))"))
        connection.execute(
            text(
                "INSERT INTO passages SELECT n, array_fill(0, ARRAY[4095])::real[] || n::real"
                " FROM generate_series(1, 3) AS n"
            )
        )
        nearest = text(
            "SELECT id FROM passages ORDER BY embedding <->"
            " (array_fill(0, ARRAY[4095])::real[] || 2.1::real)::vector LIMIT 1"
        )
        assert connection.scalar(nearest) == 2


def test_migrations_go_up_and_down(database):
    schema = f"test_{uuid.uuid4().hex}"
    config = Config(str(Path(__file__).parents[1] / "api" / "alembic.ini"))
    with connect("app", options=f"-c search_path={schema}") as connection:
        connection.execute(text(f"CREATE SCHEMA {schema}"))
        connection.commit()
        config.attributes["connection"] = connection
        try:
            command.upgrade(config, "head")
            assert "app_metadata" in inspect(connection).get_table_names()
            command.check(config)  # the models and the migrations agree

            command.downgrade(config, "base")
            assert inspect(connection).get_table_names() == ["alembic_version"]
            command.upgrade(config, "head")
        finally:
            connection.rollback()
            connection.execute(text(f"DROP SCHEMA {schema} CASCADE"))
            connection.commit()


def test_health_passes(database):
    response = client(settings_for("app")).get("/health")
    assert (response.status_code, response.json()) == (200, {"status": "ok"})


def test_health_fails_cleanly_when_the_database_is_down():
    settings = Settings(app_db_host="127.0.0.1", app_db_port=1, app_db_password="hidden-value")
    response = client(settings).get("/health")
    assert response.status_code == 503
    assert response.json() == {
        "error": {"code": "service_unavailable", "message": "The database is not available."}
    }


def test_errors_share_one_shape_and_hide_details():
    app = create_app(Settings(app_db_password="unused"))

    @app.get("/crash")
    def crash():
        raise RuntimeError("private detail")

    @app.get("/number")
    def number(n: int):
        return n

    @app.get("/teapot")
    def teapot():
        raise HTTPException(418, "No coffee.")

    api = TestClient(app, raise_server_exceptions=False)
    crashed = api.get("/crash")
    assert crashed.status_code == 500
    assert crashed.json()["error"]["code"] == "internal_server_error"
    assert "private" not in crashed.text and "RuntimeError" not in crashed.text

    invalid = api.get("/number", params={"n": "private-input"})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["fields"][0]["field"] == "query.n"
    assert "private-input" not in invalid.text

    assert api.get("/missing").json()["error"]["code"] == "not_found"
    assert api.get("/teapot").json()["error"]["message"] == "No coffee."


def test_missing_password_is_named():
    with pytest.raises(ConfigError, match="APP_DB_PASSWORD is not set"):
        create_app(Settings())


def test_password_with_url_characters_survives():
    url = Settings(app_db_password="p@ss/w:rd%").database_url()
    assert url.password == "p@ss/w:rd%"
    assert "p@ss" not in str(url)
