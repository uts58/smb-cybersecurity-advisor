"""Create nist_passages"""

import sqlalchemy as sa
from alembic import op
from alembic.util import CommandError
from sqlalchemy.types import UserDefinedType

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    schema = op.get_bind().scalar(
        sa.text("SELECT extnamespace::regnamespace::text FROM pg_extension WHERE extname = 'vector'")
    )
    if schema is None:
        raise CommandError(
            "The app database needs the pgvector extension. As an administrator, run "
            "CREATE EXTENSION vector; in it, then start again."
        )

    class Vector(UserDefinedType):
        def get_col_spec(self, **kw) -> str:
            return f"{schema}.vector"

    op.create_table(
        "nist_passages",
        sa.Column("embedding_model", sa.Text(), nullable=False),
        sa.Column("content_version", sa.Text(), nullable=False),
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("framework", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=True),
        sa.Column("control_id", sa.Text(), nullable=True),
        sa.Column("name", sa.Text(), nullable=True),
        sa.Column("section", sa.Text(), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(), nullable=False),
        sa.PrimaryKeyConstraint(
            "embedding_model", "content_version", "id", name=op.f("pk_nist_passages")
        ),
    )
    # The MCP server's login gets no rights of its own. It can read this table because
    # everyone can, and no later table, because PostgreSQL keeps new ones private.
    op.execute("GRANT SELECT ON nist_passages TO PUBLIC")


def downgrade() -> None:
    op.drop_table("nist_passages")
