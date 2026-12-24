import uuid
from datetime import datetime, timezone

import chromadb

_DB_PATH = "data/chat_history"
_COLLECTION = "sessions"


class ChatHistory:
    def __init__(self):
        self._client = chromadb.PersistentClient(path=_DB_PATH)
        self._col = self._client.get_or_create_collection(_COLLECTION)

    @staticmethod
    def new_session_id() -> str:
        return str(uuid.uuid4())[:8]

    def save_message(self, session_id: str, role: str, content: str) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        self._col.add(
            ids=[f"{session_id}_{ts}_{role}"],
            documents=[content],
            metadatas=[{"session_id": session_id, "role": role, "ts": ts}],
        )

    def load_session(self, session_id: str) -> list[dict]:
        results = self._col.get(
            where={"session_id": {"$eq": session_id}},
            include=["documents", "metadatas"],
        )
        if not results["ids"]:
            return []
        pairs = sorted(
            zip(results["metadatas"], results["documents"]),
            key=lambda x: x[0].get("ts", ""),
        )
        return [{"role": m["role"], "content": doc} for m, doc in pairs]

    def list_sessions(self) -> list[str]:
        results = self._col.get(include=["metadatas"])
        seen: set[str] = set()
        ids: list[str] = []
        for m in results.get("metadatas") or []:
            sid = m.get("session_id", "")
            if sid and sid not in seen:
                seen.add(sid)
                ids.append(sid)
        return ids
