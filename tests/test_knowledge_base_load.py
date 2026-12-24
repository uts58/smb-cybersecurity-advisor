import json

import pytest

from mcp_server.config import Settings
from mcp_server.embedding import EmbeddingClient, EmbeddingError
from mcp_server.knowledge_base import KnowledgeBaseError, init_knowledge_base
from tests.fake_vendor import fake_vector


def write_passages(path, rows):
    path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")


@pytest.fixture
def settings(vendor, tmp_path):
    kb = tmp_path / "kb.jsonl"
    write_passages(kb, [{"id": f"nist/{i}", "text": f"passage {i}"} for i in range(10)])
    return Settings(
        embedding_base_url=vendor.base_url + "/",
        embedding_api_key="test-key",
        embedding_batch_size=4,
        kb_path=str(kb),
    )


def test_load_sends_url_key_and_model_in_batches(vendor, chroma, settings):
    kb = init_knowledge_base(settings)
    assert [len(r["body"]["input"]) for r in vendor.requests] == [4, 4, 2]
    for r in vendor.requests:
        assert r["path"] == "/v1/embeddings"
        assert r["key"] == "test-key"
        assert r["body"]["model"] == "Qwen/Qwen3-Embedding-8B"
        assert r["body"]["encoding_format"] == "float"
    # Documents go without an instruction, and each keeps its own vector.
    assert vendor.requests[0]["body"]["input"][0] == "passage 0"
    row = kb.collection.get(ids=["nist/1"], include=["embeddings", "documents"])
    assert row["documents"] == ["passage 1"]
    assert list(row["embeddings"][0]) == pytest.approx(fake_vector("passage 1"))


def test_second_start_makes_no_calls(vendor, chroma, settings):
    init_knowledge_base(settings)
    vendor.requests.clear()
    init_knowledge_base(settings)
    assert vendor.requests == []


def test_interrupted_load_fails_then_resumes(vendor, chroma, settings):
    vendor.fail_after = 1
    with pytest.raises(KnowledgeBaseError, match="stopped at 4 of 10") as e:
        init_knowledge_base(settings)
    assert "test-key" not in str(e.value)
    vendor.fail_after = None
    vendor.requests.clear()
    kb = init_knowledge_base(settings)
    assert sum(len(r["body"]["input"]) for r in vendor.requests) == 6
    assert kb.collection.count() == 10


def test_rate_limits_are_retried(vendor, chroma, settings):
    vendor.errors = [(429, "slow down")] * 5
    assert init_knowledge_base(settings).collection.count() == 10


def test_other_model_is_refused_in_the_same_collection(vendor, chroma, settings):
    settings.chroma_collection = "shared"
    init_knowledge_base(settings)
    settings.embedding_model = "other-model"
    with pytest.raises(KnowledgeBaseError, match="was made with embedding model"):
        init_knowledge_base(settings)


def test_collection_without_a_recorded_model_is_refused(vendor, chroma, settings):
    chroma.create_collection("old", embedding_function=None)
    settings.chroma_collection = "old"
    with pytest.raises(KnowledgeBaseError, match="unknown"):
        init_knowledge_base(settings)


def test_an_upgrade_does_not_serve_the_old_passages(vendor, chroma, settings, tmp_path):
    # What earlier versions left behind: passages known only by their position.
    model = settings.embedding_model.lower()
    old = chroma.create_collection(
        "cyber_knowledge_nist_qwen_qwen3_embedding_8b",
        embedding_function=None,
        metadata={"embedding_model": model},
    )
    old.add(ids=["id_0"], documents=["old"], embeddings=[[0.5] * 8], metadatas=[{"page": 1}])
    found = init_knowledge_base(settings).retrieve("anything", top_k=20)
    assert {r["text"] for r in found} == {f"passage {i}" for i in range(10)}
    assert old.count() == 1  # left alone

    # The same again when one passage changes later.
    rows = [{"id": f"nist/{i}", "text": f"passage {i}"} for i in range(9)]
    write_passages(tmp_path / "kb.jsonl", [*rows, {"id": "nist/9", "text": "changed"}])
    found = init_knowledge_base(settings).retrieve("anything", top_k=20)
    assert {r["text"] for r in found} == {f"passage {i}" for i in range(9)} | {"changed"}


def test_named_collection_with_old_passages_is_refused(vendor, chroma, settings, tmp_path):
    settings.chroma_collection = "mine"
    init_knowledge_base(settings)
    write_passages(tmp_path / "kb.jsonl", [{"id": "nist/0", "text": "changed"}])
    with pytest.raises(KnowledgeBaseError, match="different version of the knowledge base"):
        init_knowledge_base(settings)


@pytest.mark.parametrize("rows", [[{"text": "a"}], [{"id": "x", "text": "a"}] * 2, []])
def test_passages_without_their_own_id_are_refused(vendor, chroma, settings, tmp_path, rows):
    write_passages(tmp_path / "kb.jsonl", rows)
    with pytest.raises(KnowledgeBaseError, match="needs an 'id' of its own"):
        init_knowledge_base(settings)


def test_missing_passage_file_is_refused(vendor, chroma, settings):
    settings.kb_path = "nowhere.jsonl"
    with pytest.raises(KnowledgeBaseError, match="check KB_PATH"):
        init_knowledge_base(settings)


def test_qwen3_queries_get_an_instruction(vendor, chroma, settings):
    init_knowledge_base(settings).retrieve("What is MFA?")
    (sent,) = vendor.requests[-1]["body"]["input"]
    assert sent.startswith("Instruct: ") and sent.endswith("\nQuery:What is MFA?")


def test_other_models_get_the_plain_query(vendor, settings):
    settings.embedding_model = "other-model"
    EmbeddingClient(settings.embedding_endpoint()).embed_query("What is MFA?")
    assert vendor.requests[-1]["body"]["input"] == ["What is MFA?"]


@pytest.mark.parametrize("count", [0, 1])
def test_wrong_number_of_vectors_is_an_error(vendor, settings, monkeypatch, count):
    data = [{"object": "embedding", "index": 0, "embedding": [0.5]}] * count
    monkeypatch.setattr(
        vendor, "answer", lambda r: (200, {"object": "list", "model": "m", "data": data})
    )
    with pytest.raises(EmbeddingError):
        EmbeddingClient(settings.embedding_endpoint()).embed_documents(["a", "b"])
