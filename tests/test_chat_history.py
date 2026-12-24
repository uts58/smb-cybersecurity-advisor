import sqlite3
from contextlib import closing

from chat_history import ChatHistory


def test_messages_come_back_in_order_and_per_session(tmp_path):
    history = ChatHistory(tmp_path)
    history.save_message("a", "user", "Hi")
    history.save_message("b", "user", "Other")
    history.save_message("a", "assistant", "Hello")
    assert ChatHistory(tmp_path).load_session("a") == [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
    ]
    assert history.load_session("missing") == []


def test_chats_from_earlier_versions_are_copied_once(tmp_path):
    # The table ChromaDB 1.5.9 kept them in, with the columns that matter.
    with closing(sqlite3.connect(tmp_path / "chroma.sqlite3")) as db, db:
        db.execute("CREATE TABLE embedding_metadata (id INTEGER, key TEXT, string_value TEXT)")
        for i, role, words, ts in ((1, "assistant", "Hello", "2"), (2, "user", "Hi", "1")):
            values = {"session_id": "old", "role": role, "chroma:document": words, "ts": ts}
            db.executemany(
                "INSERT INTO embedding_metadata VALUES (?, ?, ?)",
                [(i, k, v) for k, v in values.items()],
            )
    for _ in range(2):
        assert ChatHistory(tmp_path).load_session("old") == [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello"},
        ]


def test_an_unreadable_old_file_does_not_stop_the_app(tmp_path):
    (tmp_path / "chroma.sqlite3").write_text("not a database, but long enough to be read")
    assert ChatHistory(tmp_path).load_session("old") == []
