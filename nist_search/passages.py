"""Reads the passage file. Knows nothing about where the passages are stored."""

import hashlib
import json
from pathlib import Path


# What a passage can hold, and the matching columns of the nist_passages table.
FIELDS = ("id", "framework", "kind", "control_id", "name", "section", "text")


class PassageFileError(RuntimeError):
    """The passage file is missing or cannot be used."""


def load_passages(path: str) -> list[dict]:
    """One dict per passage, each with a unique ``id``, its ``framework`` and ``text``."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        raise PassageFileError(f"Knowledge base file {path!r} not found; check KB_PATH") from None
    passages = [json.loads(line) for line in lines if line.strip()]
    ids = {p.get("id") for p in passages}
    if not passages or None in ids or len(ids) != len(passages):
        raise PassageFileError(f"Every passage in {path!r} needs an 'id' of its own")
    for p in passages:
        if not (p.get("framework") and p.get("text")) or not p.keys() <= set(FIELDS):
            raise PassageFileError(
                f"Passage {p['id']!r} in {path!r} needs a framework and text, and may "
                f"have only these fields: {', '.join(FIELDS)}"
            )
    return passages


def content_version(passages: list[dict]) -> str:
    """Changes whenever any passage does, so stored copies can be told apart."""
    content = json.dumps(passages, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(content.encode()).hexdigest()[:12]


def citation(passage: dict) -> str:
    """How an answer should name this passage as its source."""
    framework = passage.get("framework", "Unknown source")
    if passage.get("control_id"):
        return f"{framework} {passage['control_id']}: {passage['name']}"
    return f"{framework}, {passage.get('section', 'no section given')}"
