import json

import pytest

from eval import run_ragas
from eval.run_ragas import EvalSettings, answer_endpoint, judge_endpoint, kb_settings
from vendor import ConfigError

CFG = run_ragas.load_config(run_ragas.ROOT / "eval" / "configs" / "default.yaml")


def test_default_judge_is_not_the_default_answer_model():
    s = EvalSettings(groq_api_key="k")
    assert judge_endpoint(CFG, s).model != answer_endpoint(CFG, s).model


def test_judge_key_order():
    def key(**kw):
        return judge_endpoint(CFG, EvalSettings(**kw)).api_key.get_secret_value()

    assert key(judge_api_key="judge", llm_api_key="chat") == "judge"
    assert key(llm_api_key="chat") == "chat"
    assert key(groq_api_key="groq") == "groq"
    with pytest.raises(ConfigError, match="JUDGE_API_KEY is not set"):
        key(llm_api_key="chat", llm_base_url="https://other.example/v1")


def test_config_can_override_models():
    cfg = {**CFG, "llm": {"model": "a"}, "embedding": {"model": "b"}}
    assert answer_endpoint(cfg, EvalSettings(llm_api_key="k")).model == "a"
    assert kb_settings(cfg).embedding_model == "b"


def test_judge_request_reaches_the_vendor(vendor):
    from pydantic import BaseModel

    class Verdict(BaseModel):
        ok: bool

    cfg = {**CFG, "judge": {**CFG["judge"], "base_url": vendor.base_url}}
    vendor.chat_replies = [{"content": '{"ok": true}'}]
    judge = judge_endpoint(cfg, EvalSettings(judge_api_key="judge-key"))
    assert run_ragas.build_judge_llm(cfg, judge).generate("Judge this", Verdict).ok
    (sent,) = vendor.requests
    assert sent["key"] == "judge-key"
    assert sent["body"]["model"] == CFG["judge"]["model"]
    assert sent["body"]["max_tokens"] == 8192
    assert sent["body"]["reasoning_format"] == "hidden"


def test_results_from_other_models_are_not_mixed(tmp_path):
    path = tmp_path / "r.json"
    path.write_text(json.dumps([{"id": "q1", "models": {"answer": "a"}}]), encoding="utf-8")
    assert run_ragas.load_done_ids(path, {"answer": "a"}) == {"q1"}
    with pytest.raises(SystemExit, match="results_path"):
        run_ragas.load_done_ids(path, {"answer": "b"})
