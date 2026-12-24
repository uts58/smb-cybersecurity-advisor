"""Check the draft check-up content, and work out results from answers.

    python content/check.py                        check everything
    python content/check.py --show                 also print the worked examples
    python content/check.py --official ids.txt     also check NIST IDs against a list, one per line
"""

import argparse
import json
import re
from functools import cache
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ("questions", "risks", "rules", "steps", "nist", "examples")
LEVELS = ("low", "medium", "high")
COSTS = ("free", "low", "medium", "high")
NOT_SURE = "not_sure"
RANK = {level: i for i, level in enumerate(LEVELS)}
BANNED = r"\$|\b(CIS|compliant|certified|guaranteed|ransomware|MFA|endpoint|posture)\b"


def load(folder=HERE):
    return {f: json.loads((Path(folder) / f"{f}.json").read_text(encoding="utf-8")) for f in FILES}


def by_id(items):
    return {item["id"]: item for item in items}


# --- Working out results ---


def matches(condition, answers):
    """The questions that satisfy a condition, or an empty list if it doesn't match."""
    hits = [
        q for q, wanted in condition["if"].items()
        if set(wanted) & (answers[q] if isinstance(answers[q], frozenset) else {answers[q]})
    ]
    return hits if len(hits) >= condition.get("at_least", len(condition["if"])) else []


def resolve(content, people, given):
    """Check the answers, then fill in 'not sure' and skipped ones. Returns (answers, unsure).

    An answer to a question that should have been skipped is ignored.
    """
    questions = by_id(content["questions"]["questions"])
    if unknown := set(given) - set(questions):
        raise ValueError(f"unknown questions: {sorted(unknown)}")
    answers, unsure = {}, set()
    for qid, q in questions.items():
        if any({"people": people, **given}.get(k) in v for k, v in q.get("skip_when", {}).items()):
            answers[qid] = q.get("skipped_as")
            continue
        if qid not in given:
            raise ValueError(f"no answer for {qid}")
        value = given[qid]
        if value == NOT_SURE:
            unsure.add(qid)
            value = q["assumed"]
        multi = q.get("multi", False)
        if multi == isinstance(value, str):
            raise ValueError(f"{qid} takes {'a list' if multi else 'one answer'}")
        chosen = frozenset(value) if multi else frozenset([value])
        alone = {o["id"] for o in q["options"] if o.get("exclusive")}
        if not chosen or chosen - {o["id"] for o in q["options"]} or (len(chosen) > 1 and chosen & alone):
            raise ValueError(f"bad answer for {qid}: {value!r}")
        answers[qid] = chosen if multi else value
    return answers, unsure


def rate(part, answers):
    """One half of a risk: (level, why, questions behind it)."""
    for level in ("high", "medium"):
        for condition in part[level]:
            if hits := matches(condition, answers):
                return level, condition["why"], hits
    return part["otherwise"]["level"], part["otherwise"]["why"], []


def rate_risk(content, risk_id, answers):
    rule = content["rules"]["rules"][risk_id]
    likely, harm = rate(rule["likely"], answers), rate(rule["harm"], answers)
    return content["rules"]["matrix"][likely[0]][harm[0]], likely, harm


def questions_used(content, risk_id):
    rule = content["rules"]["rules"][risk_id]
    found = {q for part in rule.values() for level in ("high", "medium") for c in part[level] for q in c["if"]}
    return [q["id"] for q in content["questions"]["questions"] if q["id"] in found]


def what_if(content, risk_id, people, given, qid):
    """Every level this risk could take once one 'not sure' question is answered."""
    q = by_id(content["questions"]["questions"])[qid]
    options = [[o["id"]] if q.get("multi") else o["id"] for o in q["options"]]
    return {rate_risk(content, risk_id, resolve(content, people, {**given, qid: o})[0])[0] for o in options}


def evaluate(content, people, given):
    """Answers in; ranked risks, plan steps and notes out."""
    if people not in by_id(content["questions"]["setup"]["options"]):
        raise ValueError(f"unknown size: {people}")
    answers, unsure = resolve(content, people, given)
    results = []
    for position, risk in enumerate(content["risks"]["risks"]):
        level, likely, harm = rate_risk(content, risk["id"], answers)
        opened = []
        for qid in questions_used(content, risk["id"]):
            if qid in unsure:
                reach = {RANK[x] for x in what_if(content, risk["id"], people, given, qid)}
                opened.append({
                    "question": qid,
                    "could_drop": LEVELS[min(reach)] if min(reach) < RANK[level] else None,
                    "could_rise": LEVELS[max(reach)] if max(reach) > RANK[level] else None,
                })
        results.append({
            "id": risk["id"], "level": level, "likely": likely[0], "harm": harm[0],
            "why": [likely[1], harm[1]], "from": list(dict.fromkeys(likely[2] + harm[2])),
            "open": opened, "position": position,
        })
    results.sort(key=lambda r: (-RANK[r["level"]], -RANK[r["likely"]], -RANK[r["harm"]], r["position"]))
    levels = {r["id"]: r["level"] for r in results}
    many = content["rules"]["not_sure"]["many"]["at_least"]
    return {
        "risks": results,
        "steps": plan(content, people, answers, levels),
        "notes": [n["id"] for n in content["rules"]["notes"] if matches(n, answers)],
        "outcome": "all_low" if set(levels.values()) == {"low"} else None if "high" in levels.values() else "no_high",
        "mostly_guesses": len(unsure) >= many,
    }


def plan(content, people, answers, levels):
    chosen = []
    for step in content["steps"]["steps"]:
        if step.get("people", people) != people:
            continue
        if "show_if_level" in step:
            show = step["show_if_level"] in levels.values()
        else:
            show = any(matches({"if": c}, answers) for c in step["show_if"])
        if show:
            chosen.append((max(RANK[levels[r]] for r in step["risks"]), step))
    chosen.sort(key=lambda s: (
        s[1].get("always_last", False), -s[0], -RANK[s[1]["help"]],
        s[1]["effort_hours"], COSTS.index(s[1]["cost"]), s[1]["order"],
    ))
    groups, urgent, out = content["steps"]["groups"], 0, []
    for level, step in chosen:
        when = "year"
        if level and not step.get("always_last"):
            urgent += 1
            if urgent <= groups["this_month"]["size"]:
                when = "this_month"
            elif urgent <= groups["this_month"]["size"] + groups["three_months"]["size"]:
                when = "three_months"
        out.append({"id": step["id"], "when": when})
    return out


# --- Checks. Each returns a list of problems. ---


def nist_ids(content):
    return {i for kind in ("csf", "sp800_53") for i in content["nist"][kind]}


def check_references(content):
    problems = []
    questions = by_id(content["questions"]["questions"])
    risks, steps = by_id(content["risks"]["risks"]), content["steps"]["steps"]
    for name, items in (("question", content["questions"]["questions"]), ("risk", content["risks"]["risks"]), ("step", steps)):
        ids = [i["id"] for i in items]
        problems += [f"duplicate {name} id {i}" for i in set(ids) if ids.count(i) > 1]
    if set(content["rules"]["rules"]) != set(risks):
        problems.append("risks and rules don't list the same IDs")

    def answers_exist(condition, where):
        for qid, wanted in condition.items():
            known = {o["id"] for o in questions[qid]["options"]} if qid in questions else set()
            problems.extend(f"{where}: unknown answer {qid}.{a}" for a in wanted if a not in known)

    for qid, q in questions.items():
        assumed = q["assumed"] if q.get("multi") else [q["assumed"]]
        answers_exist({qid: assumed}, "assumed")
        skip = dict(q.get("skip_when", {}))
        sizes = {o["id"] for o in content["questions"]["setup"]["options"]}
        problems += [f"{qid}: unknown size {s}" for s in skip.pop("people", []) if s not in sizes]
        answers_exist(skip, qid)
        if "skipped_as" in q:
            answers_exist({qid: [q["skipped_as"]]}, "skipped_as")
    for note in content["rules"]["notes"]:
        answers_exist(note["if"], note["id"])
    for risk_id, rule in content["rules"]["rules"].items():
        for part in rule.values():
            for level in ("high", "medium"):
                for condition in part[level]:
                    answers_exist(condition["if"], risk_id)
    for step in steps:
        for condition in step.get("show_if", []):
            answers_exist(condition, step["id"])
        for risk_id in step["risks"]:
            if risk_id not in risks:
                problems.append(f"{step['id']}: unknown risk {risk_id}")
            elif "show_if" in step and not {q for c in step["show_if"] for q in c} & set(questions_used(content, risk_id)):
                problems.append(f"{step['id']} says it lowers {risk_id}, but shares no question with it")
        if step["cost"] not in COSTS or step["help"] not in LEVELS:
            problems.append(f"{step['id']}: unknown cost or help label")

    used = set()
    for item in [*content["risks"]["risks"], *steps, *content["rules"]["notes"]]:
        for kind in ("csf", "sp800_53"):
            for i in item.get(kind, []):
                used.add(i)
                if i not in content["nist"][kind]:
                    problems.append(f"{item['id']}: {i} is not in nist.json")
        if item.get("source", "judgment") not in {"judgment", *content["nist"]["sources"]}:
            problems.append(f"{item['id']}: unknown source")
    problems += [f"nist.json: {i} is never used" for i in sorted(nist_ids(content) - used)]
    for risk_id, rule in content["rules"]["rules"].items():
        for part in rule.values():
            for level in ("high", "medium"):
                for condition in part[level]:
                    if condition["basis"].split(":")[0] not in {"judgment", *content["nist"]["sources"]}:
                        problems.append(f"{risk_id}: unknown basis {condition['basis']!r}")
    return problems


def check_official(content, official):
    """Compare our NIST IDs with an official list of valid ones."""
    return [f"{i} is not in the official NIST list" for i in sorted(nist_ids(content) - set(official))]


def choices(question):
    """Every real answer as (value, rank). A list answer ranks as its most sensitive item."""
    ranks = {o["id"]: o["rank"] for o in question["options"]}
    if not question.get("multi"):
        return list(ranks.items())
    alone = [o["id"] for o in question["options"] if o.get("exclusive")]
    mixable = [i for i in ranks if i not in alone]
    groups = (c for n in range(1, len(mixable) + 1) for c in combinations(mixable, n))
    return [*(((i,), ranks[i]) for i in alone), *((c, max(ranks[i] for i in c)) for c in groups)]


def check_levels(content):
    """Try every combination of the answers each risk uses, 'not sure' included."""
    problems = []
    questions = by_id(content["questions"]["questions"])
    for q in questions.values():
        ranks = dict(choices(q))
        assumed = tuple(q["assumed"]) if q.get("multi") else q["assumed"]
        if ranks[assumed] <= min(ranks.values()):
            problems.append(f"{q['id']}: 'not sure' counts as the best answer")

    safest = {q["id"]: min(choices(q), key=lambda c: c[1])[0] for q in questions.values()}
    for people, risk_id in product(("solo", "team"), by_id(content["risks"]["risks"])):
        used = questions_used(content, risk_id)
        real = [choices(questions[q]) for q in used]

        @cache
        def rated(values):
            answers, _ = resolve(content, people, {**safest, **dict(zip(used, values))})
            level, likely, harm = rate_risk(content, risk_id, answers)
            return RANK[level], RANK[likely[0]], RANK[harm[0]]

        seen = {rated(values)[0] for values in product(*([v for v, _ in c] + [NOT_SURE] for c in real))}
        problems += [f"{risk_id} can never be {level} for a {people} business" for level in LEVELS if RANK[level] not in seen]
        for combo in product(*real):
            values, here = tuple(v for v, _ in combo), None
            for i, (_, rank) in enumerate(combo):
                for other, other_rank in real[i]:
                    if other_rank > rank:
                        continue
                    here = here or rated(values)
                    safer = rated((*values[:i], other, *values[i + 1:]))
                    if any(s > h for s, h in zip(safer, here)):
                        problems.append(f"{risk_id}: {used[i]}={other} is safer than {values[i]} but raises the risk")
    return sorted(set(problems))


def check_every_risk_has_a_step(content):
    """A Medium or High risk must always come with a step that lowers it."""
    problems = set()
    questions = by_id(content["questions"]["questions"])
    safest = {q["id"]: min(choices(q), key=lambda c: c[1])[0] for q in questions.values()}
    steps = [s for s in content["steps"]["steps"] if "show_if" in s]
    for people, risk_id in product(("solo", "team"), by_id(content["risks"]["risks"])):
        used = questions_used(content, risk_id)
        for values in product(*([v for v, _ in choices(questions[q])] for q in used)):
            answers, _ = resolve(content, people, {**safest, **dict(zip(used, values))})
            if rate_risk(content, risk_id, answers)[0] == "low":
                continue
            if not any(
                risk_id in s["risks"] and s.get("people", people) == people
                and any(matches({"if": c}, answers) for c in s["show_if"]) for s in steps
            ):
                problems.add(f"{risk_id} can be Medium or High with no step for a {people} business")
    return sorted(problems)


def check_wording(content):
    problems = [f"{f}.json is not marked DRAFT" for f in FILES if content[f]["status"] != "DRAFT"]
    problems += [f"{f}.json has a different version" for f in FILES if content[f]["version"] != content["questions"]["version"]]
    shown = {f: content[f] for f in FILES if f not in ("nist", "examples")}
    problems += [f"wording not allowed: {m[0]}" for m in re.finditer(BANNED, json.dumps(shown))]
    return problems


def check_examples(content):
    problems = []
    for example in content["examples"]["examples"]:
        got = evaluate(content, example["people"], example["answers"])
        actual = {
            "risks": [[r["id"], r["level"]] for r in got["risks"]],
            "steps": [[s["id"], s["when"]] for s in got["steps"]],
            "notes": got["notes"], "outcome": got["outcome"], "mostly_guesses": got["mostly_guesses"],
        }
        if actual != example["expected"]:
            problems.append(f"example {example['id']} gives {json.dumps(actual)}")
    return problems


CHECKS = (check_references, check_levels, check_every_risk_has_a_step, check_wording, check_examples)


def main():
    parser = argparse.ArgumentParser(description="Check the draft check-up content.")
    parser.add_argument("--show", action="store_true", help="print the worked examples")
    parser.add_argument("--official", type=Path, help="file of valid NIST IDs, one per line")
    args = parser.parse_args()
    content = load()
    if args.show:
        for example in content["examples"]["examples"]:
            print(f"\n{example['name']}")
            print(json.dumps(evaluate(content, example["people"], example["answers"]), indent=2))
    problems = [p for check in CHECKS for p in check(content)]
    if args.official:
        problems += check_official(content, args.official.read_text(encoding="utf-8").split())
    print("\n".join(problems) or "All checks passed.")
    return bool(problems)


if __name__ == "__main__":
    raise SystemExit(main())
