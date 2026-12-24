from sqlalchemy import Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import UserDefinedType

from .database import Base


class Vector(UserDefinedType):
    """pgvector's type, with no fixed length: that depends on the embedding model."""

    cache_ok = True

    def get_col_spec(self, **kw) -> str:
        return "vector"


class AppMetadata(Base):
    """Facts about this installation. Holds no business data."""

    __tablename__ = "app_metadata"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class NistPassage(Base):
    """NIST's public text and its embeddings. Every login may read this table, so it
    must never hold anything about a customer.

    One full set of rows for each embedding model and version of the text. There is no
    vector index: the search compares every row of one set, which is exact.
    """

    __tablename__ = "nist_passages"

    embedding_model: Mapped[str] = mapped_column(Text, primary_key=True)
    content_version: Mapped[str] = mapped_column(Text, primary_key=True)
    id: Mapped[str] = mapped_column(Text, primary_key=True)
    framework: Mapped[str] = mapped_column(Text)
    kind: Mapped[str | None] = mapped_column(Text)
    control_id: Mapped[str | None] = mapped_column(Text)
    name: Mapped[str | None] = mapped_column(Text)
    section: Mapped[str | None] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[str] = mapped_column(Vector)
