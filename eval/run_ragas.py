"""RAGAS eval over a configurable dataset, generator, embedding, and judge.

Driven by a YAML config (see ``eval/configs/default.yaml`` for the schema).
Uses the modern ``ragas.metrics.collections`` per-row ``.ascore()`` pattern.
Writes per-row results incrementally so a rate-limit interruption is
resumable: rows whose ``id`` is already in the results file are skipped.

Requires: ChromaDB + the TEI endpoint named in the config, ``GROQ_API_KEY``,
and (if ``judge.provider == openai``) ``OPENAI_API_KEY``.
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

# Reasoning-model judges (gpt-oss-*) emit JSON containing tabular glyphs like
# the radical sign that crash Windows' default cp1252 stdout. Force UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import pandas as pd
import yaml
from langchain_groq import ChatGroq
from openai import AsyncOpenAI
from ragas.embeddings import OpenAIEmbeddings as RagasOpenAIEmbeddings
from ragas.llms import llm_factory
from ragas.metrics.collections import AnswerRelevancy, ContextRecall, Faithfulness

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import prompts  # noqa: E402
from agent.config import Settings as AgentSettings  # noqa: E402
from mcp_server.config import Settings as KBSettings  # noqa: E402
from mcp_server.knowledge_base import init_knowledge_base  # noqa: E402

GROQ_OPENAI_BASE = "https://api.groq.com/openai/v1"
OPENAI_BASE = "https://api.openai.com/v1"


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


def load_done_ids(results_path: Path) -> set[str]:
    if not results_path.exists():
        return set()
    try:
        data = json.loads(results_path.read_text(encoding="utf-8"))
        return {row["id"] for row in data if "id" in row}
    except (json.JSONDecodeError, KeyError, TypeError):
        return set()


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


def build_kb(cfg: dict):
    emb_cfg = cfg["embedding"]
    kb_s = KBSettings(
        tei_url=emb_cfg["tei_base_url"],
        tei_model=emb_cfg["tei_model"],
        chroma_collection=emb_cfg["chroma_collection"],
    )
    return init_knowledge_base(kb_s)


def build_gen_llm(cfg: dict, agent_s: AgentSettings) -> ChatGroq:
    llm_cfg = cfg["llm"]
    if llm_cfg["provider"] != "groq":
        raise NotImplementedError(
            f"Generator provider {llm_cfg['provider']!r} not yet supported"
        )
    return ChatGroq(
        model=llm_cfg["model"],
        temperature=llm_cfg.get("temperature", 0.1),
        groq_api_key=agent_s.groq_api_key,
    )


def build_judge_llm(cfg: dict, agent_s: AgentSettings):
    j = cfg["judge"]
    # max_tokens default in ragas is 1024 — too small for reasoning judges
    # (gpt-oss-*, o-series), which spend ~1000-2000 tokens on chain-of-thought
    # before emitting the structured output. Bump to 8192 across the board.
    max_tokens = j.get("max_tokens", 8192)
    if j["provider"] == "groq":
        client = AsyncOpenAI(api_key=agent_s.groq_api_key, base_url=GROQ_OPENAI_BASE)
        return llm_factory(
            model=j["model"], provider="openai", client=client, max_tokens=max_tokens
        )
    if j["provider"] == "openai":
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            sys.exit("OPENAI_API_KEY required for judge.provider=openai")
        client = AsyncOpenAI(api_key=api_key, base_url=OPENAI_BASE)
        return llm_factory(
            model=j["model"], provider="openai", client=client, max_tokens=max_tokens
        )
    raise ValueError(f"Unknown judge provider: {j['provider']!r}")


def build_embeddings(cfg: dict):
    emb_cfg = cfg["embedding"]
    client = AsyncOpenAI(api_key="not-needed", base_url=f"{emb_cfg['tei_base_url']}/v1")
    return RagasOpenAIEmbeddings(client=client, model=emb_cfg["tei_model"])


async def score_one(row, kb, gen_llm, rag_prompt, faith, recall, relevancy, top_k):
    retrieved = kb.retrieve(row["question"], top_k=top_k)
    ctx_texts = [r["text"] for r in retrieved]
    prompt = rag_prompt.format(
        context="\n\n---\n\n".join(ctx_texts), question=row["question"]
    )
    answer = (await gen_llm.ainvoke(prompt)).content

    # strictness=1 — Groq's chat API only supports n=1, so answer_relevancy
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


async def run_eval(cfg_path: Path, *, dry_run: bool = False) -> None:
    cfg = load_config(cfg_path)
    if dry_run:
        print(f"Config: {cfg_path}")
        print(json.dumps(cfg, indent=2, default=str))
        return

    agent_s = AgentSettings()
    if not agent_s.groq_api_key:
        sys.exit("GROQ_API_KEY is required")

    version = cfg.get("prompt_version", agent_s.prompt_version)
    rag_prompt = prompts.eval_rag(version)
    results_path = (ROOT / cfg["results_path"]).resolve()

    print(f"Run name      : {cfg.get('run_name', cfg_path.stem)}")
    print(f"Embedding     : {cfg['embedding']['name']}")
    print(f"Generator LLM : {cfg['llm']['model']} ({cfg['llm']['provider']})")
    print(f"Judge LLM     : {cfg['judge']['model']} ({cfg['judge']['provider']})")
    print(f"Results path  : {results_path.relative_to(ROOT)}")

    kb = build_kb(cfg)
    gen_llm = build_gen_llm(cfg, agent_s)
    judge_llm = build_judge_llm(cfg, agent_s)
    embeddings = build_embeddings(cfg)

    faith = Faithfulness(llm=judge_llm)
    recall = ContextRecall(llm=judge_llm)
    relevancy = AnswerRelevancy(llm=judge_llm, embeddings=embeddings, strictness=1)

    dataset_path = resolve_dataset_path(cfg)
    eval_set = load_eval_set(dataset_path)
    rag_rows = [r for r in eval_set if r.get("category") in ("knowledge", "application")]

    done = load_done_ids(results_path)
    todo = [r for r in rag_rows if r["id"] not in done]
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
        append_row(results_path, scored)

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
    return p.parse_args()


def main() -> None:
    args = parse_args()
    asyncio.run(run_eval(Path(args.config).resolve(), dry_run=args.dry_run))


if __name__ == "__main__":
    main()
