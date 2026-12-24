import json
import re
import threading

import pytest
from sqlalchemy import text

from api.config import Settings as DatabaseSettings
from api.database import make_engine
from nist_search.config import Settings
from nist_search.embedding import EmbeddingClient, EmbeddingError
from nist_search.load import load
from nist_search.search import KnowledgeBaseError, open_knowledge_base
from tests.fake_vendor import fake_vector


def write_passages(path, rows):
    path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")


def passage(i, words=None):
    return {"id": f"nist/{i}", "framework": "NIST", "text": words or f"passage {i}"}


@pytest.fixture
def settings(vendor, tmp_path):
    kb = tmp_path / "kb.jsonl"
    write_passages(kb, [passage(i) for i in range(10)])
    return Settings(
        embedding_base_url=vendor.base_url + "/",
        embedding_api_key="test-key",
        embedding_batch_size=4,
        kb_path=str(kb),
    )


def stored(library) -> int:
    with library.app.connect() as db:
        return db.scalar(text("SELECT count(*) FROM nist_passages"))


def sent(vendor) -> int:
    return sum(len(r["body"]["input"]) for r in vendor.requests)


def found(kb) -> set[str]:
    return {r["text"] for r in kb.retrieve("anything", top_k=50)}


def test_load_sends_url_key_and_model_in_batches(vendor, library, settings, capsys):
    load(settings, library.app)
    assert [len(r["body"]["input"]) for r in vendor.requests] == [4, 4, 2]
    for r in vendor.requests:
        assert r["path"] == "/v1/embeddings"
        assert r["key"] == "test-key"
        assert r["body"]["model"] == "Qwen/Qwen3-Embedding-8B"
        assert r["body"]["encoding_format"] == "float"
    # Documents go without an instruction, and each keeps its own vector.
    assert vendor.requests[0]["body"]["input"][0] == "passage 0"
    with library.app.connect() as db:
        row = db.execute(
            text("SELECT text, embedding::text FROM nist_passages WHERE id = 'nist/1'")
        ).one()
    assert row[0] == "passage 1"
    assert json.loads(row[1]) == pytest.approx(fake_vector("passage 1"))
    output = capsys.readouterr().out
    assert "8/10 passages" in output and "ready" in output
    assert "test-key" not in output


def test_second_load_makes_no_calls(vendor, library, settings, capsys):
    load(settings, library.app)
    vendor.requests.clear()
    load(settings, library.app)
    assert vendor.requests == []
    assert "Nothing was sent" in capsys.readouterr().out


def test_interrupted_load_is_not_served_then_resumes(vendor, library, settings):
    vendor.fail_after = 1
    with pytest.raises(KnowledgeBaseError, match="stopped at 4 of 10") as e:
        load(settings, library.app)
    assert "test-key" not in str(e.value)
    with pytest.raises(KnowledgeBaseError, match="4 of 10 NIST passages are loaded"):
        open_knowledge_base(settings, library.reader)
    vendor.fail_after = None
    vendor.requests.clear()
    load(settings, library.app)
    assert sent(vendor) == 6
    assert stored(library) == 10


def test_rate_limits_are_retried(vendor, library, settings):
    vendor.errors = [(429, "slow down")] * 5
    load(settings, library.app)
    assert stored(library) == 10


def test_two_loads_at_once_pay_once(vendor, library, settings, capsys):
    first_call, finish = threading.Event(), threading.Event()
    answer = vendor.answer

    def slow_answer(request):
        first_call.set()
        finish.wait(20)
        return answer(request)

    vendor.answer = slow_answer
    errors = []

    def run():
        try:
            load(settings, library.app)
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=run) for _ in range(2)]
    threads[0].start()
    assert first_call.wait(20)
    threads[1].start()
    while "Another load is running" not in capsys.readouterr().out:
        assert threads[1].is_alive()
        threads[1].join(0.05)
    finish.set()
    for t in threads:
        t.join(20)
    assert errors == []
    assert sent(vendor) == stored(library) == 10


def test_models_and_versions_never_mix(vendor, library, settings, tmp_path):
    load(settings, library.app)
    old = open_knowledge_base(settings, library.reader)
    before = {f"passage {i}" for i in range(10)}
    after = before - {"passage 0"} | {"changed"}

    # One passage changes, and the new version is only partly loaded.
    write_passages(tmp_path / "kb.jsonl", [passage(0, "changed"), *map(passage, range(1, 10))])
    vendor.fail_after = len(vendor.requests) + 1
    with pytest.raises(KnowledgeBaseError, match="stopped at 4 of 10"):
        load(settings, library.app)
    vendor.fail_after = None
    assert found(old) == before
    load(settings, library.app)
    assert found(open_knowledge_base(settings, library.reader)) == after

    # Another model, whose vectors have another length.
    settings.embedding_model = "other-model"
    with pytest.raises(KnowledgeBaseError, match="0 of 10"):
        open_knowledge_base(settings, library.reader)
    vendor.embed = lambda t: fake_vector(t)[:5]
    load(settings, library.app)
    assert found(open_knowledge_base(settings, library.reader)) == after
    vendor.embed = fake_vector
    assert found(old) == before
    assert stored(library) == 30


def test_model_name_capitals_do_not_load_again(vendor, library, settings):
    load(settings, library.app)
    vendor.requests.clear()
    settings.embedding_model = settings.embedding_model.upper()
    load(settings, library.app)
    assert vendor.requests == []


def test_vectors_that_change_length_are_refused(vendor, library, settings):
    vendor.fail_after = 1
    with pytest.raises(KnowledgeBaseError):
        load(settings, library.app)
    vendor.fail_after = None
    vendor.embed = lambda t: fake_vector(t)[:5]
    with pytest.raises(KnowledgeBaseError, match="changed length"):
        load(settings, library.app)
    assert stored(library) == 4


def test_database_errors_are_short_and_hide_the_password(vendor, settings):
    login = DatabaseSettings(app_db_host="127.0.0.1", app_db_port=1, app_db_password="hidden")
    with pytest.raises(KnowledgeBaseError, match="The app database reported") as e:
        load(settings, make_engine(login))
    assert "hidden" not in str(e.value) and len(str(e.value)) < 400
    assert vendor.requests == []


def test_missing_table_is_explained(vendor, library, settings):
    with pytest.raises(KnowledgeBaseError, match="api-migrate"):
        load(settings, library.empty)
    assert vendor.requests == []


@pytest.mark.parametrize(
    "rows", [[{"framework": "NIST", "text": "a"}], [passage(1)] * 2, []]
)
def test_passages_without_their_own_id_are_refused(settings, tmp_path, rows):
    write_passages(tmp_path / "kb.jsonl", rows)
    with pytest.raises(KnowledgeBaseError, match="needs an 'id' of its own"):
        load(settings, None)


@pytest.mark.parametrize("change", [{"text": ""}, {"framework": None}, {"page": 1}])
def test_passages_that_do_not_fit_the_table_are_refused(settings, tmp_path, change):
    write_passages(tmp_path / "kb.jsonl", [passage(1) | change])
    with pytest.raises(KnowledgeBaseError, match=re.escape("'nist/1'")):
        load(settings, None)


def test_missing_passage_file_is_refused(settings):
    settings.kb_path = "nowhere.jsonl"
    with pytest.raises(KnowledgeBaseError, match="check KB_PATH"):
        load(settings, None)


def test_qwen3_queries_get_an_instruction(vendor, library, settings):
    load(settings, library.app)
    open_knowledge_base(settings, library.reader).retrieve("What is MFA?")
    (query,) = vendor.requests[-1]["body"]["input"]
    assert query.startswith("Instruct: ") and query.endswith("\nQuery:What is MFA?")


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
