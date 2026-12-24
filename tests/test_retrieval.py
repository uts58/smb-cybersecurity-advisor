import json
from pathlib import Path

import numpy as np
import pytest

from nist_search.config import Settings
from nist_search.load import load
from nist_search.passages import load_passages
from nist_search.search import open_knowledge_base
from tests.fake_vendor import word_vector

DATA = Path(__file__).resolve().parents[1] / "data"


def test_search_matches_an_exact_calculation(vendor, library):
    """All 1,186 passages at the real vector length, against plain NumPy."""
    vendor.embed = word_vector
    settings = Settings(
        embedding_base_url=vendor.base_url,
        embedding_api_key="k",
        embedding_model="words",
        embedding_batch_size=128,
        kb_path=str(DATA / "knowledge_base.jsonl"),
    )
    load(settings, library.app)
    kb = open_knowledge_base(settings, library.reader)
    passages = load_passages(settings.kb_path)

    questions = (DATA / "eval_dataset_v2.jsonl").read_text(encoding="utf-8").splitlines()
    queries = [json.loads(q)["question"] for q in questions]
    queries += [p["name"] for p in passages if p.get("name")][::8]
    assert len(queries) > 180

    stored = np.array([word_vector(p["text"]) for p in passages])
    stored /= np.linalg.norm(stored, axis=1, keepdims=True)
    for query in queries:
        vector = np.array(word_vector(query))
        distances = 1 - stored @ (vector / np.linalg.norm(vector))
        best = np.argsort(distances)[:5]
        results = kb.retrieve(query)
        assert [r["id"] for r in results] == [passages[i]["id"] for i in best], query
        assert [r["score"] for r in results] == pytest.approx(distances[best], abs=1e-5)

    # Each result has the passage's own fields, without empty ones, plus the score.
    by_id = {p["id"]: p for p in passages}
    everything = kb.retrieve(queries[0], top_k=2000)
    assert len(everything) == len(passages)
    for result in everything:
        assert isinstance(result.pop("score"), float)
        assert result == by_id[result["id"]]
