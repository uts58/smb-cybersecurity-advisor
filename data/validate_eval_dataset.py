"""Validate data/eval_dataset_v2.jsonl against the schema and against the KB.

Exits 0 on success, non-zero on the first failure. Prints stratification
counts by source_doc x difficulty x category at the end.
"""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V2_PATH = ROOT / "data" / "eval_dataset_v2.jsonl"
KB_PATH = ROOT / "data" / "knowledge_base.jsonl"

REQUIRED_KEYS = {
    "id", "category", "difficulty", "source_doc", "source_function",
    "generated_by", "question", "ground_truth", "expected_chunks",
}
ENUMS = {
    "category": {"knowledge", "application"},
    "difficulty": {"easy", "medium", "hard"},
    "source_doc": {"NIST CSF 2.0", "NIST SP 800-53 Rev 5", "CIS Controls v8"},
    "generated_by": {"human", "llm-verified"},
}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    rows = load_jsonl(V2_PATH)
    kb_ids = {json.loads(line)["id"] for line in KB_PATH.read_text(encoding="utf-8").splitlines() if line.strip()}

    for i, row in enumerate(rows):
        missing = REQUIRED_KEYS - row.keys()
        if missing:
            sys.exit(f"row {i} ({row.get('id', '?')}): missing keys {missing}")
        for k, allowed in ENUMS.items():
            if row[k] not in allowed:
                sys.exit(f"row {i} ({row['id']}): {k}={row[k]!r} not in {allowed}")
        if not isinstance(row["expected_chunks"], list) or not row["expected_chunks"]:
            sys.exit(f"row {i} ({row['id']}): expected_chunks must be a non-empty list")
        for cid in row["expected_chunks"]:
            if cid not in kb_ids:
                sys.exit(f"row {i} ({row['id']}): expected_chunks contains unknown KB id {cid!r}")

    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        dups = [k for k, v in Counter(ids).items() if v > 1]
        sys.exit(f"duplicate ids: {dups}")

    print(f"OK  {len(rows)} rows validated.\n")

    by_src = Counter(r["source_doc"] for r in rows)
    by_diff = Counter(r["difficulty"] for r in rows)
    by_cat = Counter(r["category"] for r in rows)
    by_gen = Counter(r["generated_by"] for r in rows)

    print("By source_doc:")
    for k, v in sorted(by_src.items()):
        print(f"  {k:25s} {v}")
    print(f"\nBy difficulty: {dict(by_diff)}")
    print(f"By category  : {dict(by_cat)}")
    print(f"By generated : {dict(by_gen)}")

    print("\nsource_doc x difficulty x category:")
    cube = Counter((r["source_doc"], r["difficulty"], r["category"]) for r in rows)
    for (s, d, c), n in sorted(cube.items()):
        print(f"  {s:25s} {d:6s} {c:12s} {n}")

    return 0


if __name__ == "__main__":
    sys.exit(main())