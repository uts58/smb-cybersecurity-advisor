"""Stores the NIST passages and their embeddings in the app database.

Run once with ``python -m nist_search.load``. It is safe to run again: it embeds only
what is missing. Each embedding model and each version of the text gets its own full
set of rows, so a set in use is never changed.
"""

import sys

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from api.config import Settings as DatabaseSettings
from api.database import make_engine
from vendor import ConfigError

from .config import Settings
from .embedding import EmbeddingClient, EmbeddingError
from .passages import FIELDS, PassageFileError, content_version, load_passages
from .search import KnowledgeBaseError, explain, model_key, to_vector

# Any fixed number will do. This one spells "NIST".
_LOCK = {"key": 0x4E495354}

_STORED = text(
    "SELECT id, vector_dims(embedding) FROM nist_passages"
    " WHERE embedding_model = :model AND content_version = :version"
)
_INSERT = text(
    f"INSERT INTO nist_passages (embedding_model, content_version, {', '.join(FIELDS)}, embedding)"
    f" VALUES (:model, :version, {', '.join(f':{f}' for f in FIELDS)}, CAST(:embedding AS vector))"
    # The lock already prevents this. It is not kept behind some connection poolers.
    " ON CONFLICT DO NOTHING"
)


def _say(message: str) -> None:
    print(message, flush=True)


def load(settings: Settings, engine: Engine) -> None:
    emb = EmbeddingClient(settings.embedding_endpoint(), settings.embedding_batch_size)
    try:
        passages = load_passages(settings.kb_path)
    except PassageFileError as e:
        raise KnowledgeBaseError(str(e)) from None
    try:
        with engine.connect() as db:
            db.detach()  # so that closing it really ends the session, and the lock with it
            if not db.scalar(text("SELECT pg_try_advisory_lock(:key)"), _LOCK):
                _say("Another load is running. Waiting for it to finish...")
                db.execute(text("SELECT pg_advisory_lock(:key)"), _LOCK)
            _load_missing(db, emb, passages)
    except SQLAlchemyError as e:
        raise KnowledgeBaseError(explain(e)) from None


def _load_missing(db, emb: EmbeddingClient, passages: list[dict]) -> None:
    """Saves after each batch, so an interrupted load loses at most one."""
    total = len(passages)
    key = {"model": model_key(emb.model), "version": content_version(passages)}
    stored = dict(db.execute(_STORED, key).tuples().all())
    db.commit()
    missing = [p for p in passages if p["id"] not in stored]
    if not missing:
        _say(f"All {total} NIST passages are already loaded for {emb.model}. Nothing was sent.")
        return
    done = total - len(missing)
    size = next(iter(stored.values()), None)
    _say(f"Sending {len(missing)} NIST passages to {emb.base_url} (model {emb.model})...")
    for start in range(0, len(missing), emb.batch_size):
        batch = missing[start : start + emb.batch_size]
        try:
            vectors = emb.embed_documents([p["text"] for p in batch])
        except EmbeddingError as e:
            raise KnowledgeBaseError(
                f"Load stopped at {done} of {total} passages. Start it again to continue "
                f"from there. {e}"
            ) from None
        size = size or len(vectors[0])
        if any(len(v) != size for v in vectors):
            raise KnowledgeBaseError(
                f"Load stopped at {done} of {total} passages. The vendor's vectors for "
                f"{emb.model!r} changed length, so they cannot be compared with the {size} "
                "numbers per passage stored before. See Troubleshooting in README.md."
            )
        rows = [
            {**dict.fromkeys(FIELDS), **p, **key, "embedding": to_vector(v)}
            for p, v in zip(batch, vectors)
        ]
        db.execute(_INSERT, rows)
        db.commit()
        done += len(batch)
        _say(f"  {done}/{total} passages")
    _say("The NIST library is ready.")


def main() -> None:
    try:
        load(Settings(), make_engine(DatabaseSettings()))
    except (ConfigError, KnowledgeBaseError) as e:
        sys.exit(f"NIST library not loaded: {e}")


if __name__ == "__main__":
    main()
