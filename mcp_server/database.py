from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from api.database import make_engine
from nist_search.search import KnowledgeBase, KnowledgeBaseError, explain, open_knowledge_base

from .config import Settings

# Tables this login can read, other than the passages. Leaves out PostgreSQL's own
# tables and those that belong to an extension.
_OTHER_TABLES = text(
    "SELECT n.nspname || '.' || c.relname"
    " FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
    " WHERE c.relkind IN ('r', 'p', 'v', 'm', 'f') AND c.relname <> 'nist_passages'"
    " AND n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'"
    " AND has_schema_privilege(n.oid, 'USAGE') AND has_any_column_privilege(c.oid, 'SELECT')"
    " AND NOT EXISTS (SELECT FROM pg_depend d WHERE d.classid = 'pg_class'::regclass"
    "  AND d.objid = c.oid AND d.deptype = 'e')"
    " ORDER BY 1 LIMIT 3"
)


def check_access(engine: Engine) -> None:
    """Refuse a login that could read customer data, such as the app's own.

    PostgreSQL enforces the limit. This catches a MCP_DB_USER that has no such limit.
    """
    try:
        with engine.connect() as db:
            tables = db.scalars(_OTHER_TABLES).all()
    except SQLAlchemyError as e:
        raise KnowledgeBaseError(
            f"{explain(e)}. If the login was refused, create it as described under "
            "'The MCP server's login' in README.md."
        ) from None
    if tables:
        raise KnowledgeBaseError(
            f"MCP_DB_USER can read more than the NIST passages: {', '.join(tables)}. Use a "
            "login of its own, as described under 'The MCP server's login' in README.md."
        )


def connect(settings: Settings) -> KnowledgeBase:
    """The knowledge base, read through the MCP server's own login."""
    engine = make_engine(settings.database_settings())
    check_access(engine)
    return open_knowledge_base(settings, engine)
