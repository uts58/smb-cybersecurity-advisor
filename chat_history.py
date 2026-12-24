import logging
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

_FOLDER = Path("data/chat_history")

# Earlier versions kept chats in ChromaDB, which stored them in an SQLite file.
_OLD_CHATS = """
SELECT
  max(CASE WHEN key = 'session_id' THEN string_value END),
  max(CASE WHEN key = 'role' THEN string_value END),
  max(CASE WHEN key = 'chroma:document' THEN string_value END),
  max(CASE WHEN key = 'ts' THEN string_value END) AS ts
FROM embedding_metadata GROUP BY id ORDER BY ts
"""


class ChatHistory:
    """The Streamlit chat's saved messages, in one SQLite file."""

    def __init__(self, folder: Path = _FOLDER):
        folder.mkdir(parents=True, exist_ok=True)
        self._path = folder / "chats.db"
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")  # so that two starts cannot both copy old chats
            if db.execute("PRAGMA user_version").fetchone()[0] == 0:
                db.execute("CREATE TABLE messages (session_id, role, content, ts)")
                db.executemany(
                    "INSERT INTO messages VALUES (?, ?, ?, ?)",
                    _old_messages(folder / "chroma.sqlite3"),
                )
                db.execute("PRAGMA user_version = 1")

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path)

    @staticmethod
    def new_session_id() -> str:
        return str(uuid.uuid4())[:8]

    def save_message(self, session_id: str, role: str, content: str) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as db, db:
            db.execute(
                "INSERT INTO messages VALUES (?, ?, ?, ?)", (session_id, role, content, ts)
            )

    def load_session(self, session_id: str) -> list[dict]:
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT role, content FROM messages WHERE session_id = ? ORDER BY ts, rowid",
                (session_id,),
            ).fetchall()
        return [{"role": role, "content": content} for role, content in rows]


def _old_messages(path: Path) -> list[tuple]:
    """Chats saved by earlier versions. Their file is read, never changed."""
    if not path.exists():
        return []
    try:
        with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as db:
            return [row for row in db.execute(_OLD_CHATS) if all(row)]
    except sqlite3.Error as e:
        logger.warning("Chats from an earlier version could not be copied from %s: %s", path, e)
        return []
