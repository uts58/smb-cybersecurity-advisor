"""The passages and the control list, checked against the counts NIST publishes."""

import json
import re
from collections import Counter
from pathlib import Path

import pytest

from nist_search.passages import citation, load_passages

DATA = Path(__file__).resolve().parents[1] / "data"
CSF, SP53 = "NIST CSF 2.0", "NIST SP 800-53 Rev 5"

# Counted in NIST CSWP 29, Appendix A.
CSF_SUBCATEGORIES = {
    "GV.OC": 5, "GV.RM": 7, "GV.RR": 4, "GV.PO": 2, "GV.OV": 3, "GV.SC": 10,
    "ID.AM": 7, "ID.RA": 10, "ID.IM": 4,
    "PR.AA": 6, "PR.AT": 2, "PR.DS": 4, "PR.PS": 6, "PR.IR": 4,
    "DE.CM": 5, "DE.AE": 6,
    "RS.MA": 5, "RS.AN": 4, "RS.CO": 2, "RS.MI": 2,
    "RC.RP": 6, "RC.CO": 2,
}  # fmt: skip


@pytest.fixture(scope="module")
def passages():
    return load_passages(str(DATA / "knowledge_base.jsonl"))


@pytest.fixture(scope="module")
def controls():
    return json.loads((DATA / "nist_controls.json").read_text(encoding="utf-8"))


def test_every_passage_says_where_it_comes_from(passages):
    for p in passages:
        assert p["text"].strip() and p["framework"].startswith("NIST ")
        if p["kind"] == "prose":
            assert p["section"] and "control_id" not in p
            assert not re.fullmatch(r"(?i)page \d+", p["section"])
        else:
            assert p["control_id"] and p["name"]
            # The text names its own source, because the eval passes on only the text.
            assert p["text"].startswith(citation(p))


def test_all_csf_functions_categories_and_subcategories_are_present(passages):
    ids = {
        kind: [p["control_id"] for p in passages if p["framework"] == CSF and p["kind"] == kind]
        for kind in ("function", "category", "subcategory")
    }
    assert sorted(ids["function"]) == ["DE", "GV", "ID", "PR", "RC", "RS"]
    assert set(ids["category"]) == CSF_SUBCATEGORIES.keys() and len(ids["category"]) == 22
    assert Counter(i.split("-")[0] for i in ids["subcategory"]) == CSF_SUBCATEGORIES
    assert len(ids["subcategory"]) == 106


def test_all_sp_800_53_controls_are_present(passages):
    kinds = Counter(p["kind"] for p in passages if p["framework"] == SP53)
    # Release 5.2.0, without the withdrawn controls.
    assert (kinds["family"], kinds["control"], kinds["enhancement"]) == (20, 300, 714)


def test_control_list_matches_the_passages(passages, controls):
    listed = [(c["framework"], c["kind"], c["id"], c["name"]) for c in controls["controls"]]
    assert len(set(listed)) == len(listed)
    assert listed == [
        (p["framework"], p["kind"], p["control_id"], p["name"])
        for p in passages
        if p["kind"] != "prose"
    ]


def test_withdrawn_controls_are_listed_apart_and_point_to_valid_ones(controls):
    valid = {(c["framework"], c["id"]) for c in controls["controls"]}
    withdrawn = {(w["framework"], w["id"]) for w in controls["withdrawn"]}
    assert not valid & withdrawn
    for w in controls["withdrawn"]:
        for see in w["see"]:
            assert (w["framework"], see) in valid | withdrawn, w


def test_no_source_markup_is_left_in_the_text(passages):
    for p in passages:
        assert not re.search(r"\{\{|\]\(|_odp|_prm_", p["text"]), p["id"]
        if p["id"] != "sp800-53r5/SC-30(3)":  # stray ] is NIST's
            assert p["text"].count("[") == p["text"].count("]"), p["id"]


@pytest.mark.parametrize("control_id, name, excerpt", [
    ("IA-2", "Identification and Authentication (Organizational Users)",
     "Uniquely identify and authenticate organizational users"),
    ("AC-2(1)", "Account Management | Automated System Account Management",
     "Support the management of system accounts using [Assignment: organization-defined "),
    ("PE-6(1)", "Monitoring Physical Access | Intrusion Alarms and Surveillance Equipment",
     "physical intrusion alarms and surveillance equipment"),
    ("AC-1", "Policy and Procedures",
     "[Selection (one or more): organization-level; mission/business process-level; "
     "system-level] access control policy"),
    ("PR.AA-03", "Users, services, and hardware are authenticated", "multifactor authentication"),
])  # fmt: skip
def test_known_passages(passages, control_id, name, excerpt):
    (p,) = [p for p in passages if p.get("control_id") == control_id]
    assert p["name"] == name and excerpt in p["text"]
