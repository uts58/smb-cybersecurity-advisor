import pytest
from unittest.mock import MagicMock
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from mcp_server.knowledge_base import KnowledgeBase


# ── KnowledgeBase.retrieve ─────────────────────────────────────────────────────

def make_kb(ids, documents, metadatas, distances=None):
    """Return a KnowledgeBase backed by mock collection and embedding function."""
    mock_emb = MagicMock()
    mock_emb.embed_query.return_value = [0.1, 0.2, 0.3]
    mock_col = MagicMock()
    mock_col.query.return_value = {
        "ids": [ids],
        "documents": [documents],
        "metadatas": [metadatas],
        "distances": [distances] if distances else None,
    }
    return KnowledgeBase(collection=mock_col, emb=mock_emb)


def test_retrieve_returns_correct_shape():
    kb = make_kb(
        ids=["id_0", "id_1"],
        documents=["doc A", "doc B"],
        metadatas=[{"source": "NIST CSF 2.0"}, {"source": "NIST SP 800-53"}],
        distances=[0.1, 0.3],
    )
    results = kb.retrieve("firewall", top_k=2)
    assert len(results) == 2
    assert results[0]["text"] == "doc A"
    assert results[0]["source"] == "NIST CSF 2.0"
    assert results[0]["score"] == pytest.approx(0.1)


def test_retrieve_score_defaults_to_zero_when_no_distances():
    kb = make_kb(
        ids=["id_0"],
        documents=["doc A"],
        metadatas=[{"source": "NIST"}],
        distances=None,
    )
    results = kb.retrieve("test", top_k=1)
    assert results[0]["score"] == 0.0


def test_retrieve_passes_top_k():
    kb = make_kb(["id_0"], ["doc"], [{}], [0.0])
    kb.retrieve("query", top_k=7)
    kb.collection.query.assert_called_once_with(
        query_embeddings=[[0.1, 0.2, 0.3]], n_results=7
    )
