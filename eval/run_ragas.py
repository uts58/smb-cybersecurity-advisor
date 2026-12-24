"""RAGAS eval over a configurable dataset, generator, embedding, and judge.

Driven by a YAML config (see ``eval/configs/default.yaml`` for the schema).
Uses the modern ``ragas.metrics.collections`` per-row ``.ascore()`` pattern.
Writes per-row results incrementally so a rate-limit interruption is
resumable: rows whose ``id`` is already in the results file are skipped.

Requires: the NIST library loaded in the app database, the same ``LLM_*`` and ``EMBEDDING_*`` settings as the app,
and ``JUDGE_LLM_*`` settings for the judge.
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

# Some reasoning-model judges emit JSON containing tabular glyphs like
# the radical sign that crash Windows' default cp1252 stdout. Force UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import pandas as pd
import yaml
from openai import AsyncOpenAI
from pydantic import SecretStr
from ragas.embeddings.base import BaseRagasEmbedding
from ragas.llms import llm_factory
from ragas.metrics.collections import AnswerRelevancy, ContextRecall, Faithfulness

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import prompts  # noqa: E402
from agent.agent import build_chat_model  # noqa: E402
from agent.config import Settings as AgentSettings  # noqa: E402
from mcp_server.config import Settings as KBSettings  # noqa: E402
from mcp_server.database import connect  # noqa: E402
from nist_search.embedding import EmbeddingClient  # noqa: E402
from nist_search.search import KnowledgeBaseError  # noqa: E402
from vendor import ConfigError, Endpoint, make_endpoint  # noqa: E402


class EvalSettings(AgentSettings):
    """The app's chat settings, plus the judge's."""

    judge_llm_base_url: str = ""
    judge_llm_api_key: SecretStr = SecretStr("")
    judge_llm_model: str = ""

    def judge_endpoint(self) -> Endpoint:
        """The judge's vendor, from the ``JUDGE_LLM_*`` settings."""
        return make_endpoint(
            "JUDGE_LLM",
            self.judge_llm_base_url,
            self.judge_llm_api_key.get_secret_value(),
            self.judge_llm_model,
        )


class RelevancyEmbeddings(BaseRagasEmbedding):
    """Lets RAGAS compare questions using the app's own embedding client."""

    def __init__(self, emb: EmbeddingClient):
        super().__init__()
        self._emb = emb

    def embed_text(self, text: str, **kwargs) -> list[float]:
        return self._emb.embed_documents([text])[0]

    async def aembed_text(self, text: str, **kwargs) -> list[float]:
        return await asyncio.to_thread(self.embed_text, text)


def load_config(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def resolve_dataset_path(cfg: dict) -> Path:
    name = cfg.get("dataset", "data/eval_dataset.jsonl")
    p = ROOT / name
    if p.exists():
        return p
    fallback = ROOT / "data" / "eval_dataset.jsonl"
    print(f"WARN: dataset {p} missing, falling back to {fallback.relative_to(ROOT)}")
    return fallback


def load_eval_set(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_done_ids(results_path: Path, models: dict[str, str]) -> set[str]:
    """IDs already scored. Exits if they were scored with different models."""
    if not results_path.exists():
        return set()
    try:
        data = json.loads(results_path.read_text(encoding="utf-8"))
        done = {row["id"] for row in data if "id" in row}
    except (json.JSONDecodeError, KeyError, TypeError):
        return set()
    if any(row.get("models") != models for row in data):
        sys.exit(
            f"{results_path} holds rows from other models than {models}. "
            "Set a new results_path in the config."
        )
    return done


def append_row(results_path: Path, row: dict) -> None:
    results_path.parent.mkdir(parents=True, exist_ok=True)
    existing: list[dict] = []
    if results_path.exists():
        try:
            existing = json.loads(results_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing = []
    existing.append(row)
    results_path.write_text(json.dumps(existing, indent=2), encoding="utf-8")


def kb_settings(cfg: dict) -> KBSettings:
    """The app's embedding settings, with any overrides from the config."""
    emb_cfg = cfg.get("embedding") or {}
    return KBSettings(**({"embedding_model": emb_cfg["model"]} if emb_cfg.get("model") else {}))


def answer_endpoint(cfg: dict, s: EvalSettings) -> Endpoint:
    """The app's chat vendor, with a different model if the config names one."""
    model = (cfg.get("llm") or {}).get("model")
    return (s.model_copy(update={"llm_model": model}) if model else s).chat_endpoint()


def build_judge_llm(cfg: dict, judge: Endpoint):
    j = cfg.get("judge") or {}
    client = AsyncOpenAI(api_key=judge.api_key.get_secret_value(), base_url=judge.base_url)
    # max_tokens default in ragas is 1024 — too small for reasoning judges, which
    # can spend 1000-2000 tokens on reasoning before the structured output.
    kwargs = {"max_tokens": j.get("max_tokens", 8192)}
    if j.get("extra_body"):
        kwargs["extra_body"] = j["extra_body"]
    return llm_factory(model=judge.model, provider="openai", client=client, **kwargs)


async def score_one(row, kb, gen_llm, rag_prompt, faith, recall, relevancy, top_k):
    retrieved = kb.retrieve(row["question"], top_k=top_k)
    ctx_texts = [r["text"] for r in retrieved]
    prompt = rag_prompt.format(
        context="\n\n---\n\n".join(ctx_texts), question=row["question"]
    )
    answer = (await gen_llm.ainvoke(prompt)).content

    # strictness=1 — not every vendor supports n>1, so answer_relevancy
    # is scored with a single reverse-engineered question per response rather
    # than the default 3-sample variance estimate.
    f = await faith.ascore(
        user_input=row["question"], response=answer, retrieved_contexts=ctx_texts
    )
    c = await recall.ascore(
        user_input=row["question"],
        retrieved_contexts=ctx_texts,
        reference=row["ground_truth"],
    )
    a = await relevancy.ascore(user_input=row["question"], response=answer)
    return {
        "id": row["id"],
        "question": row["question"],
        "answer": answer,
        "ground_truth": row["ground_truth"],
        "contexts": ctx_texts,
        "faithfulness": f.value,
        "context_recall": c.value,
        "answer_relevancy": a.value,
    }


async def run_eval(
    cfg_path: Path, *, dry_run: bool = False, limit: int | None = None
) -> None:
    cfg = load_config(cfg_path)
    if dry_run:
        print(f"Config: {cfg_path}")
        print(json.dumps(cfg, indent=2, default=str))
        return

    settings = EvalSettings()
    kb_s = kb_settings(cfg)
    try:
        answerer = answer_endpoint(cfg, settings)
        judge = settings.judge_endpoint()
        embedder = kb_s.embedding_endpoint()
    except ConfigError as e:
        sys.exit(str(e))
    if judge.model.lower() == answerer.model.lower():
        sys.exit(f"The judge and the answerer are both {judge.model!r}; pick another judge.")

    models = {"answer": answerer.model, "judge": judge.model, "embedding": embedder.model}
    version = cfg.get("prompt_version", settings.prompt_version)
    rag_prompt = prompts.eval_rag(version)
    results_path = (ROOT / cfg["results_path"]).resolve()
    done = load_done_ids(results_path, models)

    print(f"Run name      : {cfg.get('run_name', cfg_path.stem)}")
    print(f"Embedding     : {embedder.model} ({embedder.base_url})")
    print(f"Answer LLM    : {answerer.model} ({answerer.base_url})")
    print(f"Judge LLM     : {judge.model} ({judge.base_url})")
    print(f"Results path  : {results_path}")

    try:
        kb = connect(kb_s)
    except (ConfigError, KnowledgeBaseError) as e:
        sys.exit(str(e))
    gen_llm = build_chat_model(answerer, (cfg.get("llm") or {}).get("temperature", 0.1))
    judge_llm = build_judge_llm(cfg, judge)
    embeddings = RelevancyEmbeddings(kb.emb)

    faith = Faithfulness(llm=judge_llm)
    recall = ContextRecall(llm=judge_llm)
    relevancy = AnswerRelevancy(llm=judge_llm, embeddings=embeddings, strictness=1)

    dataset_path = resolve_dataset_path(cfg)
    eval_set = load_eval_set(dataset_path)
    rag_rows = [r for r in eval_set if r.get("category") in ("knowledge", "application")]

    todo = [r for r in rag_rows if r["id"] not in done][:limit]
    print(f"RAG questions : {len(rag_rows)} total, {len(done)} done, {len(todo)} to run\n")

    top_k = cfg.get("top_k", 5)
    for i, row in enumerate(todo, 1):
        print(f"[{i}/{len(todo)}] {row['id']}  {row['question'][:70]}")
        try:
            scored = await score_one(
                row, kb, gen_llm, rag_prompt, faith, recall, relevancy, top_k
            )
        except Exception as e:
            print(f"  ERROR on {row['id']}: {type(e).__name__}: {e}")
            continue
        append_row(results_path, {**scored, "models": models})

    if results_path.exists():
        final = json.loads(results_path.read_text(encoding="utf-8"))
        if final:
            df = pd.DataFrame(final)
            print("\n=== Aggregate ===")
            for metric in ("faithfulness", "context_recall", "answer_relevancy"):
                if metric in df.columns:
                    print(f"  {metric:20s} {df[metric].mean():.3f}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run RAGAS eval against the project KB.")
    p.add_argument("--config", required=True, help="Path to YAML config file")
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the resolved config and exit without contacting any service",
    )
    p.add_argument(
        "--limit",
        type=int,
        help="Score at most this many questions, then stop. Run again to continue",
    )
    args = p.parse_args()
    if args.limit is not None and args.limit < 1:
        p.error("--limit must be at least 1")
    return args


def main() -> None:
    args = parse_args()
    asyncio.run(run_eval(Path(args.config).resolve(), dry_run=args.dry_run, limit=args.limit))


if __name__ == "__main__":
    main()
