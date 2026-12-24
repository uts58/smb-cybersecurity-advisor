"""Build the knowledge base from NIST's own machine-readable catalogs.

Writes two files next to this script:

* ``knowledge_base.jsonl``: the passages the app searches
* ``nist_controls.json``: every valid control ID and name, for code to check against

Run it with ``python data/build_knowledge_base.py``. It downloads the catalogs
pinned below and stops if a checksum differs. The introductory passages come from
``nist_prose.jsonl``. Sources and terms of use are in ``SOURCES.md``.
"""

import argparse
import hashlib
import json
import re
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent

RELEASE = "v1.6.0"
COMMIT = "f0de6d8d8c059d374f15e0ae07508d82e370fc1d"
BASE_URL = f"https://raw.githubusercontent.com/usnistgov/oscal-content/{COMMIT}/nist.gov"
CSF = {
    "framework": "NIST CSF 2.0",
    "url": f"{BASE_URL}/CSF/v2.0/json/NIST_CSF_v2.0_catalog.json",
    "sha256": "0ac12904a4bcd877ec91be8e7ddc27278c88b0088c7db77d60ee24918e2563e2",
}
SP53 = {
    "framework": "NIST SP 800-53 Rev 5",
    "url": f"{BASE_URL}/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json",
    "sha256": "64ca6b4161de51ab6af098a7d101d326f14c95e1abf721396cd8a049e8115eeb",
}


def fetch(source: dict, cache: Path | None) -> dict:
    """The parsed catalog, from ``cache`` if it is there, else from GitHub."""
    cached = cache / source["url"].rsplit("/", 1)[1] if cache else None
    if cached and cached.exists():
        raw = cached.read_bytes()
    else:
        with urllib.request.urlopen(source["url"], timeout=120) as resp:
            raw = resp.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != source["sha256"]:
        raise SystemExit(f"{source['url']}: checksum is {digest}, expected {source['sha256']}")
    return json.loads(raw)["catalog"]


def label(item: dict) -> str:
    """The ID as NIST prints it, such as AC-2(1), not the zero-padded AC-02(01)."""
    return next(p["value"] for p in item["props"] if p["name"] == "label" and "class" not in p)


def is_withdrawn(item: dict) -> bool:
    return any(p["name"] == "status" and p["value"] == "withdrawn" for p in item["props"])


def part(item: dict, name: str) -> dict:
    return next(p for p in item["parts"] if p["name"] == name)


def row(framework: str, kind: str, control_id: str, name: str, body: str) -> dict:
    # The ID and name are in the text too, so that they are embedded with it.
    prefix = {"NIST CSF 2.0": "csf-2.0", "NIST SP 800-53 Rev 5": "sp800-53r5"}[framework]
    return {
        "id": f"{prefix}/{control_id}",
        "framework": framework,
        "kind": kind,
        "control_id": control_id,
        "name": name,
        "text": f"{framework} {control_id}: {name}\n\n{body}",
    }


# ── CSF 2.0 ──────────────────────────────────────────────────────────────────


def csf_rows(catalog: dict) -> tuple[list[dict], list[dict]]:
    rows, withdrawn = [], []
    framework = CSF["framework"]

    def retired(item: dict, kind: str, name: str) -> dict:
        see = [link["href"] for link in item.get("links", [])]
        return {"framework": framework, "kind": kind, "id": item["id"], "name": name, "see": see}

    for function in catalog["groups"]:
        function_name = function["title"].capitalize()
        active = [c for c in function["controls"] if not is_withdrawn(c)]
        categories = "\n".join(f"- {c['id']}: {c['title']}" for c in active)
        overview = part(function, "overview")["prose"]
        rows.append(
            row(framework, "function", function["id"], function_name,
                f"{overview}\n\nCategories in this Function:\n{categories}")
        )
        for category in function["controls"]:
            subcategories = category.get("controls", [])
            withdrawn += [
                retired(s, "subcategory", part(s, "statement")["prose"])
                for s in subcategories if is_withdrawn(s)
            ]
            if is_withdrawn(category):
                withdrawn.append(retired(category, "category", category["title"]))
                continue
            active = [s for s in subcategories if not is_withdrawn(s)]
            statement = part(category, "statement")["prose"]
            outcomes = "\n".join(f"- {s['id']}: {part(s, 'statement')['prose']}" for s in active)
            rows.append(
                row(framework, "category", category["id"], category["title"],
                    f"{statement}\n\nPart of the {function_name} ({function['id']}) Function. "
                    f"Subcategories:\n{outcomes}")
            )
            for sub in active:
                # NIST gives subcategories no title: the outcome statement is the name.
                name = part(sub, "statement")["prose"]
                body = (
                    f"Subcategory of {category['title']} ({category['id']}) "
                    f"in the {function_name} ({function['id']}) Function."
                )
                examples = [p["prose"] for p in sub["parts"] if p["name"] == "guidance"]
                if examples:
                    body += "\n\nImplementation examples:\n" + "\n".join(
                        f"- {e}" for e in examples
                    )
                rows.append(row(framework, "subcategory", sub["id"], name, body))
    return rows, withdrawn


# ── SP 800-53 ────────────────────────────────────────────────────────────────

_INSERT = re.compile(r"\{\{\s*insert: param, ([^\s}]+)\s*\}\}")


def fill_parameters(text: str, params: dict[str, dict]) -> str:
    """Show the blanks an organization fills in the way the publication prints them."""

    def fill(match: re.Match) -> str:
        param = params[match[1]]
        if "select" in param:
            many = " (one or more)" if param["select"].get("how-many") == "one-or-more" else ""
            choices = "; ".join(_INSERT.sub(fill, c) for c in param["select"]["choice"])
            return f"[Selection{many}: {choices}]"
        name = param["label"].removeprefix("organization-defined ")
        return f"[Assignment: organization-defined {name}]"

    return _INSERT.sub(fill, text)


def clean(text: str, params: dict[str, dict]) -> str:
    text = fill_parameters(text, params)
    text = re.sub(r"\[([^][]+)\]\((?:#[a-z]{2}-|[^#])[^)]*\)", r"\1", text)  # control or web link
    text = re.sub(r"\[([^][]+)\]\(#[^)]*\)", r"[\1]", text)  # citation, printed as [NAME]
    text = re.sub(r"\b([A-Z]{2})-0(\d)\b", r"\1-\2", text)  # a few IDs are zero-padded here
    return re.sub(r" +([],.;:)])", r"\1", text).strip()


def statement_lines(item: dict, params: dict[str, dict], depth: int = 0) -> list[str]:
    lines = []
    if "prose" in item:
        mark = next((p["value"] for p in item.get("props", []) if p["name"] == "label"), "")
        lines.append("  " * max(depth - 1, 0) + f"{mark} {clean(item['prose'], params)}".strip())
    for child in item.get("parts", []):
        lines += statement_lines(child, params, depth + 1)
    return lines


def sp53_rows(catalog: dict) -> tuple[list[dict], list[dict]]:
    rows, withdrawn = [], []
    framework = SP53["framework"]
    controls = [c for f in catalog["groups"] for c in f["controls"]]
    everything = controls + [e for c in controls for e in c.get("controls", [])]
    params = {p["id"]: p for c in everything for p in c.get("params", [])}
    labels = {item["id"]: label(item) for item in catalog["groups"] + everything}

    def retired(item: dict, kind: str, name: str) -> dict:
        # A link can point at one item of a control, such as #ac-2_smt.k.
        see = [labels[link["href"].lstrip("#").split("_")[0]] for link in item.get("links", [])
               if link["rel"] in ("incorporated-into", "moved-to")]
        return {"framework": framework, "kind": kind, "id": label(item), "name": name, "see": see}

    def control_row(item: dict, kind: str, name: str, lead: str = "") -> dict:
        statement = "\n".join(statement_lines(part(item, "statement"), params))
        discussion = clean(part(item, "guidance")["prose"], params)
        return row(framework, kind, label(item), name,
                   f"{lead}Control:\n{statement}\n\nDiscussion:\n{discussion}")

    for family in catalog["groups"]:
        active = [c for c in family["controls"] if not is_withdrawn(c)]
        listing = "\n".join(f"- {label(c)}: {c['title']}" for c in active)
        overview = "".join(clean(p["prose"], params) + "\n\n" for p in family.get("parts", []))
        rows.append(
            row(framework, "family", label(family), family["title"],
                f"{overview}Controls in the {family['title']} family:\n{listing}")
        )
        for control in family["controls"]:
            if is_withdrawn(control):
                withdrawn.append(retired(control, "control", control["title"]))
            else:
                rows.append(control_row(control, "control", control["title"]))
            for enhancement in control.get("controls", []):
                name = f"{control['title']} | {enhancement['title']}"
                if is_withdrawn(enhancement):
                    withdrawn.append(retired(enhancement, "enhancement", name))
                else:
                    lead = f"Control enhancement, used in addition to {label(control)}.\n\n"
                    rows.append(control_row(enhancement, "enhancement", name, lead))
    return rows, withdrawn


def build(cache: Path | None = None) -> dict[str, str]:
    """The contents of both output files, by file name."""
    csf, csf_withdrawn = csf_rows(fetch(CSF, cache))
    sp53, sp53_withdrawn = sp53_rows(fetch(SP53, cache))
    prose = [
        json.loads(line)
        for line in (DATA / "nist_prose.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    controls = {
        "source": f"https://github.com/usnistgov/oscal-content/tree/{RELEASE}",
        "controls": [
            {"framework": r["framework"], "kind": r["kind"], "id": r["control_id"],
             "name": r["name"]}
            for r in csf + sp53
        ],
        "withdrawn": csf_withdrawn + sp53_withdrawn,
    }
    return {
        "knowledge_base.jsonl": "".join(
            json.dumps(r, ensure_ascii=False) + "\n" for r in prose + csf + sp53
        ),
        # One control per line keeps the file easy to search and to compare.
        "nist_controls.json": re.sub(
            r"\n {3,}(?=[\"}\]])|\n {6,}", " ", json.dumps(controls, ensure_ascii=False, indent=2)
        ) + "\n",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the knowledge base from NIST's catalogs.")
    parser.add_argument("--cache", type=Path, help="folder that already holds the two catalogs")
    for name, content in build(parser.parse_args().cache).items():
        (DATA / name).write_text(content, encoding="utf-8", newline="\n")
        print(f"Wrote {name}: {content.count(chr(10))} lines")


if __name__ == "__main__":
    main()
