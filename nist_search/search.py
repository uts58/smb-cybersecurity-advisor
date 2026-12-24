"""Searches the NIST passages in the app database.

Give ``open_knowledge_base`` a SQLAlchemy engine. It only ever reads.
``nist_search.load`` stores the passages.
"""

from dataclasses import dataclass

from psycopg.errors import UndefinedTable
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from .config import Settings
from .embedding import EmbeddingClient
from .passages import FIELDS, PassageFileError, content_version, load_passages


class KnowledgeBaseError(RuntimeError):
    """The knowledge base cannot be used as it is."""


# Exact: compares the query with every passage of one model and one version.
_NEAREST = text(
    f"SELECT {', '.join(FIELDS)}, embedding <=> CAST(:query AS vector) AS score"
    " FROM nist_passages"
    " WHERE embedding_model = :model AND content_version = :version"
    " ORDER BY score, id LIMIT :top_k"
)
_COUNT = text(
    "SELECT count(*) FROM nist_passages"
    " WHERE embedding_model = :model AND content_version = :version"
)


def model_key(model: str) -> str:
    """Vendors spell the same model ID with different capitals."""
    return model.lower()


def to_vector(numbers: list[float]) -> str:
    """The text form pgvector reads."""
    return "[" + ",".join(map(str, numbers)) + "]"


def explain(error: SQLAlchemyError) -> str:
    """A database error in one short line, without our SQL or values."""
    cause = getattr(error, "orig", None) or error
    if isinstance(cause, UndefinedTable):
        return (
            "The app database has no nist_passages table. Apply the migrations first: "
            "docker compose up api-migrate"
        )
    return "The app database reported: " + " ".join(str(cause).split())[:300]


@dataclass(frozen=True)
class KnowledgeBase:
    """The passages for one embedding model and one version of the text."""

    engine: Engine
    emb: EmbeddingClient
    version: str

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        """The closest passages, best first. ``score`` is the cosine distance."""
        values = {
            "query": to_vector(self.emb.embed_query(query)),
            "model": model_key(self.emb.model),
            "version": self.version,
            "top_k": top_k,
        }
        with self.engine.connect() as db:
            rows = db.execute(_NEAREST, values).mappings().all()
        # Introductory passages have no control ID or name, and the rest no section.
        return [{k: v for k, v in row.items() if v is not None} for row in rows]


def open_knowledge_base(settings: Settings, engine: Engine) -> KnowledgeBase:
    """Refuses a partly loaded set, so a search never misses passages silently."""
    emb = EmbeddingClient(settings.embedding_endpoint(), settings.embedding_batch_size)
    try:
        passages = load_passages(settings.kb_path)
    except PassageFileError as e:
        raise KnowledgeBaseError(str(e)) from None
    version = content_version(passages)
    try:
        with engine.connect() as db:
            stored = db.scalar(_COUNT, {"model": model_key(emb.model), "version": version})
    except SQLAlchemyError as e:
        raise KnowledgeBaseError(explain(e)) from None
    if stored != len(passages):
        raise KnowledgeBaseError(
            f"{stored} of {len(passages)} NIST passages are loaded for embedding model "
            f"{emb.model!r}. Load the rest first: docker compose up --build nist-load"
        )
    return KnowledgeBase(engine, emb, version)
