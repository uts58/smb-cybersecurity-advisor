"""Aggregate per-row results in ``data/eval_runs/*.json`` into summary tables.

Run::

    python eval/summarize.py                       # all runs
    python eval/summarize.py 'data/eval_runs/baseline.json'
    python eval/summarize.py --by difficulty       # subgroup breakdown
    python eval/summarize.py --by source_doc

The script tolerates partial cells (still-running evals) and reports the
row count alongside each mean so partial results are not mistaken for
final ones.
"""

import argparse
import glob
import json
import sys
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "eval_dataset_v2.jsonl"
METRICS = ("faithfulness", "context_recall", "answer_relevancy")


def load_dataset_index() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for line in DATASET.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        out[row["id"]] = row
    return out


def load_cell(path: Path) -> list[dict]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def summarize_metric(rows: list[dict], metric: str) -> tuple[float | None, float | None, int]:
    vs = [r[metric] for r in rows if isinstance(r.get(metric), (int, float))]
    if not vs:
        return None, None, 0
    if len(vs) == 1:
        return vs[0], None, 1
    return mean(vs), stdev(vs), len(vs)


def fmt(x: float | None) -> str:
    return f"{x:.3f}" if x is not None else "  -  "


def overall_table(cells: list[Path]) -> None:
    print(f"{'cell':45s} {'n':>4s}  " + "  ".join(f"{m:>16s}" for m in METRICS))
    print("-" * (45 + 4 + 3 + len(METRICS) * 18))
    for p in sorted(cells):
        rows = load_cell(p)
        scores = [summarize_metric(rows, m) for m in METRICS]
        cells_str = "  ".join(
            f"{fmt(s[0]):>8s} ±{fmt(s[1] or 0.0):>6s}" for s in scores
        )
        print(f"{p.stem:45s} {len(rows):>4d}  {cells_str}")


def breakdown_table(cells: list[Path], by: str) -> None:
    ds = load_dataset_index()
    for p in sorted(cells):
        rows = load_cell(p)
        if not rows:
            continue
        print(f"\n[{p.stem}]  ({len(rows)} rows)")
        groups: dict[str, list[dict]] = {}
        for r in rows:
            key = ds.get(r["id"], {}).get(by, "?")
            groups.setdefault(key, []).append(r)
        print(f"  {by:25s} {'n':>4s}  " + "  ".join(f"{m:>11s}" for m in METRICS))
        for k in sorted(groups.keys()):
            grp = groups[k]
            print(f"  {k:25s} {len(grp):>4d}  ", end="")
            for m in METRICS:
                mu, _, _ = summarize_metric(grp, m)
                print(f"{fmt(mu):>11s}", end="  ")
            print()


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("pattern", nargs="?", default="data/eval_runs/*.json")
    p.add_argument("--by", choices=["difficulty", "category", "source_doc"], default=None,
                   help="Subgroup breakdown over the dataset_v2 schema field.")
    args = p.parse_args()

    cells = [Path(m) for m in glob.glob(str(ROOT / args.pattern))]
    cells = [c for c in cells if c.name != ".gitkeep"]
    if not cells:
        sys.exit(f"No result files matched {args.pattern!r}")

    if args.by:
        breakdown_table(cells, args.by)
    else:
        overall_table(cells)
    return 0


if __name__ == "__main__":
    sys.exit(main())