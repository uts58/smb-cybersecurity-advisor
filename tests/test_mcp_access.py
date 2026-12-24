"""The MCP server has no sign-in, so its login must not reach customer data."""

from pathlib import Path

import pytest
import yaml
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from api.database import make_engine
from mcp_server.database import check_access
from nist_search.search import KnowledgeBaseError


def test_the_mcp_login_reads_passages_and_no_table_added_later(library):
    with library.app.connect() as db:
        db.execute(text("CREATE TABLE customers_added_later (email text)"))
        db.commit()
    with library.reader.connect() as db:
        assert db.scalar(text("SELECT count(*) FROM nist_passages")) == 0
    for table in ("customers_added_later", "app_metadata"):
        with library.reader.connect() as db, pytest.raises(ProgrammingError) as e:
            db.execute(text(f"SELECT * FROM {table}"))
        assert e.value.orig.sqlstate == "42501"  # permission denied


def test_the_mcp_login_cannot_change_or_become_anything(library):
    with library.reader.connect() as db:
        for right in ("INSERT", "UPDATE", "DELETE", "TRUNCATE"):
            query = text("SELECT has_table_privilege('nist_passages', :right)")
            assert db.scalar(query, {"right": right}) is False
        for schema in (library.schema, "public"):
            query = text("SELECT has_schema_privilege(:schema, 'CREATE')")
            assert db.scalar(query, {"schema": schema}) is False
        limited = text(
            "SELECT NOT (rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication"
            " OR rolbypassrls) AND NOT EXISTS (SELECT FROM pg_auth_members WHERE member = r.oid)"
            " FROM pg_roles r WHERE rolname = current_user"
        )
        assert db.scalar(limited) is True


def test_no_migration_opens_another_table(library):
    check_access(library.reader)  # raises if any table but the passages can be read


def test_a_login_that_can_read_more_is_refused(library):
    with pytest.raises(KnowledgeBaseError, match="app_metadata"):
        check_access(library.app)
    with library.app.connect() as db:
        db.execute(text("CREATE TABLE customers (email text, note text)"))
        db.execute(text("GRANT SELECT (note) ON customers TO PUBLIC"))
        db.commit()
    with pytest.raises(KnowledgeBaseError, match="customers"):
        check_access(library.reader)


def test_a_refused_login_is_explained_without_its_password(library):
    login = library.reader_login.model_copy(update={"app_db_user": "nobody"})
    with pytest.raises(KnowledgeBaseError, match="The MCP server's login") as e:
        check_access(make_engine(login))
    assert login.app_db_password.get_secret_value() not in str(e.value)


def test_compose_does_not_give_the_mcp_server_another_login():
    path = Path(__file__).parents[1] / "docker-compose.yml"
    compose = yaml.safe_load(path.read_text(encoding="utf-8"))
    names = {e.split("=")[0] for e in compose["services"]["mcp-server"]["environment"]}
    assert {n for n in names if n.endswith("PASSWORD")} == {"MCP_DB_PASSWORD"}
    assert "APP_DB_USER" not in names
