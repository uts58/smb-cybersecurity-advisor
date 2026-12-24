import asyncio
import json
from unittest.mock import MagicMock

import pytest

from eval import run_ragas
from eval.run_ragas import EvalSettings, answer_endpoint, kb_settings
from vendor import ConfigError

CFG = run_ragas.load_config(run_ragas.ROOT / "eval" / "configs" / "default.yaml")


JUDGE = ("JUDGE_LLM_BASE_URL", "JUDGE_LLM_API_KEY", "JUDGE_LLM_MODEL")


@pytest.mark.parametrize("missing", JUDGE)
def test_missing_judge_setting_is_named(monkeypatch, missing):
    # The chat settings must not stand in for the judge's.
    for name in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.setenv(name, "https://chat.example/v1")
    for name in set(JUDGE) - {missing}:
        monkeypatch.setenv(name, "https://judge.example/v1")
    with pytest.raises(ConfigError, match=f"^{missing} is not set"):
        EvalSettings().judge_endpoint()


def test_run_stops_when_judge_and_answer_models_match(monkeypatch):
    for prefix in ("LLM", "JUDGE_LLM", "EMBEDDING"):
        monkeypatch.setenv(f"{prefix}_BASE_URL", "https://vendor.example/v1")
        monkeypatch.setenv(f"{prefix}_API_KEY", "k")
        monkeypatch.setenv(f"{prefix}_MODEL", "same-model")
    path = run_ragas.ROOT / "eval" / "configs" / "default.yaml"
    with pytest.raises(SystemExit, match="pick another judge"):
        asyncio.run(run_ragas.run_eval(path))


def test_config_can_override_models():
    cfg = {**CFG, "llm": {"model": "a"}, "embedding": {"model": "b"}}
    assert answer_endpoint(cfg, EvalSettings(llm_base_url="https://x/v1", llm_api_key="k")).model == "a"
    assert kb_settings(cfg).embedding_model == "b"


@pytest.mark.parametrize("extra_body", [None, {"option_name": "value"}])
def test_judge_request_reaches_the_vendor(vendor, monkeypatch, extra_body):
    from pydantic import BaseModel

    class Verdict(BaseModel):
        ok: bool

    for name, value in zip(JUDGE, (vendor.base_url, "judge-key", "judge-model")):
        monkeypatch.setenv(name, value)
    cfg = {**CFG, "judge": {"extra_body": extra_body}} if extra_body else CFG
    vendor.chat_replies = [{"content": '{"ok": true}'}]
    judge = EvalSettings().judge_endpoint()
    assert run_ragas.build_judge_llm(cfg, judge).generate("Judge this", Verdict).ok
    (sent,) = vendor.requests
    assert sent["key"] == "judge-key"
    assert sent["body"]["model"] == "judge-model"
    assert sent["body"]["max_tokens"] == 8192
    assert sent["body"].get("option_name") == ("value" if extra_body else None)
    standard = {"model", "messages", "max_tokens", "temperature", "top_p", "response_format"}
    assert sent["body"].keys() - {"option_name"} <= standard


def test_results_from_other_models_are_not_mixed(tmp_path):
    path = tmp_path / "r.json"
    path.write_text(json.dumps([{"id": "q1", "models": {"answer": "a"}}]), encoding="utf-8")
    assert run_ragas.load_done_ids(path, {"answer": "a"}) == {"q1"}
    with pytest.raises(SystemExit, match="results_path"):
        run_ragas.load_done_ids(path, {"answer": "b"})


def test_limit_stops_a_trial_and_the_next_run_continues(vendor, monkeypatch, tmp_path):
    config = tmp_path / "trial.yaml"
    config.write_text(
        json.dumps({**CFG, "results_path": str(tmp_path / "trial.json")}), encoding="utf-8"
    )
    for prefix in ("LLM", "JUDGE_LLM", "EMBEDDING"):
        monkeypatch.setenv(f"{prefix}_BASE_URL", vendor.base_url)
        monkeypatch.setenv(f"{prefix}_API_KEY", "k")
        monkeypatch.setenv(f"{prefix}_MODEL", prefix)
    monkeypatch.setattr(run_ragas, "connect", lambda s: MagicMock())
    scored = []

    async def score(row, *args):
        scored.append(row["id"])
        return {"id": row["id"], "faithfulness": 1, "context_recall": 1, "answer_relevancy": 1}

    monkeypatch.setattr(run_ragas, "score_one", score)
    asyncio.run(run_ragas.run_eval(config, limit=3))
    assert len(scored) == 3
    asyncio.run(run_ragas.run_eval(config))
    assert len(scored) == len(set(scored)) == 51
