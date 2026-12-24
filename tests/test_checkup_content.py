"""The draft check-up content passes its checker, and the checker catches bad content."""

import copy

import pytest

from content import check

CONTENT = check.load()
EXAMPLES = CONTENT["examples"]["examples"]
QUESTIONS = CONTENT["questions"]["questions"]


@pytest.fixture
def content():
    return copy.deepcopy(CONTENT)


def answers_for(choose):
    out = {}
    for q in QUESTIONS:
        value = choose(q["options"], key=lambda o: o["rank"])["id"]
        out[q["id"]] = [value] if q.get("multi") else value
    return out


BEST, WORST = answers_for(min), answers_for(max)


def levels(result):
    return {r["id"]: r["level"] for r in result["risks"]}


@pytest.mark.parametrize("run", check.CHECKS, ids=lambda c: c.__name__)
def test_content_passes(run):
    assert run(CONTENT) == []


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["id"])
def test_same_answers_same_result(example):
    first = check.evaluate(CONTENT, example["people"], example["answers"])
    reordered = dict(reversed(example["answers"].items()))
    assert check.evaluate(check.load(), example["people"], reordered) == first


@pytest.mark.parametrize("people", ["solo", "team"])
def test_best_answers_raise_no_alarm(people):
    result = check.evaluate(CONTENT, people, BEST)
    assert set(levels(result).values()) == {"low"}
    assert result["outcome"] == "all_low"
    # Working alone, there is no second person to check payments, so alerts are always suggested.
    assert result["steps"] == ([{"id": "payment_alerts", "when": "year"}] if people == "solo" else [])
    assert result["notes"] == []


@pytest.mark.parametrize("people", ["solo", "team"])
def test_worst_answers(people):
    result = check.evaluate(CONTENT, people, WORST)
    assert set(levels(result).values()) == {"high"}
    # Every risk ties, so the fixed order in risks.json decides.
    assert [r["id"] for r in result["risks"]] == [r["id"] for r in CONTENT["risks"]["risks"]]
    when = [s["when"] for s in result["steps"]]
    assert (when.count("this_month"), when.count("three_months")) == (4, 5)
    assert result["steps"][-1] == {"id": "review", "when": "year"}


def test_working_alone_skips_the_payment_question():
    answers = {q: a for q, a in WORST.items() if q != "payment_check"}
    solo = check.evaluate(CONTENT, "solo", answers)
    assert solo == check.evaluate(CONTENT, "solo", {**answers, "payment_check": "always"})
    team = check.evaluate(CONTENT, "team", WORST)
    assert solo["risks"] == team["risks"]
    ids = [{s["id"] for s in r["steps"]} for r in (solo, team)]
    assert ids[0] ^ ids[1] == {"payment_alerts", "second_person"}
    with pytest.raises(ValueError, match="no answer for payment_check"):
        check.evaluate(CONTENT, "team", answers)


@pytest.mark.parametrize("left_over", ["this_year", check.NOT_SURE])
def test_no_copy_skips_the_copy_test(left_over):
    no_copy = {**BEST, "copy": "none", "work_stop": "all", "copy_test": left_over}
    skipped = {q: a for q, a in no_copy.items() if q != "copy_test"}
    result = check.evaluate(CONTENT, "team", skipped)
    assert result == check.evaluate(CONTENT, "team", no_copy)
    assert next(r for r in result["risks"] if r["id"] == "locked")["harm"] == "high"


@pytest.mark.parametrize("change, level", [
    ({"second_step": "none"}, "high"),
    ({"second_step": "some"}, "medium"),
    ({"second_step": "some", "fake_email": "no"}, "high"),
    ({"second_step": "some", "passwords": "shared"}, "high"),
    ({}, "low"),
])
@pytest.mark.parametrize("data", [["none"], ["contact"], ["health"]])
def test_email_level_does_not_depend_on_data_kept(change, level, data):
    result = check.evaluate(CONTENT, "team", {**BEST, "data_kept": data, **change})
    assert levels(result)["email"] == level


def test_not_sure_is_marked_and_says_what_could_change():
    result = check.evaluate(CONTENT, "team", {**BEST, "data_kept": ["bank"], "device_lock": check.NOT_SURE})
    lost = next(r for r in result["risks"] if r["id"] == "lost")
    assert lost["level"] == "medium"
    assert lost["open"] == [{"question": "device_lock", "could_drop": "low", "could_rise": None}]


@pytest.mark.parametrize("data", ["card", "id_number", "health"])
def test_sensitive_data_adds_a_note_without_raising_a_well_run_business(data):
    result = check.evaluate(CONTENT, "team", {**BEST, "data_kept": ["contact", data]})
    assert result["notes"] == ["special_data"]
    assert set(levels(result).values()) == {"low"}


@pytest.mark.parametrize("change", [
    {"copy": "maybe"}, {"data_kept": []}, {"data_kept": "bank"}, {"data_kept": ["bank", check.NOT_SURE]},
    {"data_kept": ["none", "bank"]}, {"copy_test": "no_copy"},
    {"copy": ["none"]}, {"extra": "yes"},
])
def test_bad_answers_are_refused(change):
    with pytest.raises(ValueError):
        check.evaluate(CONTENT, "team", {**BEST, **change})


def test_missing_answer_and_unknown_size_are_refused():
    with pytest.raises(ValueError, match="no answer for copy_test"):
        check.evaluate(CONTENT, "team", {q: a for q, a in BEST.items() if q != "copy_test"})
    with pytest.raises(ValueError, match="unknown size"):
        check.evaluate(CONTENT, "huge", BEST)


# --- The checker itself must fail on broken content ---


def test_catches_unknown_ids(content):
    content["risks"]["risks"][0]["sp800_53"] = ["ZZ-99"]
    content["steps"]["steps"][0]["risks"] = ["nope"]
    content["rules"]["rules"]["lost"]["likely"]["high"][0]["if"] = {"device_lock": ["nope"]}
    found = "\n".join(check.check_references(content))
    assert "ZZ-99 is not in nist.json" in found
    assert "unknown risk nope" in found
    assert "unknown answer device_lock.nope" in found


def test_catches_a_safer_answer_that_raises_a_risk(content):
    content["rules"]["rules"]["lost"]["likely"]["high"][0]["if"] = {"device_lock": ["all_lock"]}
    assert any("is safer than" in p for p in check.check_levels(content))


def test_catches_a_level_that_cannot_be_reached(content):
    content["rules"]["rules"]["lost"]["harm"]["high"] = []
    assert "lost can never be high for a team business" in check.check_levels(content)


def test_catches_not_sure_counted_as_the_best_answer(content):
    content["questions"]["questions"][0]["assumed"] = "everyone"
    assert "second_step: 'not sure' counts as the best answer" in check.check_levels(content)


def test_catches_a_risk_left_without_a_step(content):
    content["steps"]["steps"] = [s for s in content["steps"]["steps"] if s["id"] != "second_person"]
    content["rules"]["rules"]["invoice"]["likely"]["otherwise"]["level"] = "medium"
    assert "invoice can be Medium or High with no step for a team business" in check.check_every_risk_has_a_step(content)


def test_catches_money_and_missing_draft_label(content):
    content["steps"]["steps"][0]["name"] = "Save $100"
    content["rules"]["status"] = "FINAL"
    found = check.check_wording(content)
    assert "wording not allowed: $" in found
    assert "rules.json is not marked DRAFT" in found


def test_catches_a_changed_example_result(content):
    content["examples"]["examples"][0]["expected"]["risks"][0][1] = "low"
    assert check.check_examples(content)


def test_official_list_check():
    ours = check.nist_ids(CONTENT)
    assert check.check_official(CONTENT, ours) == []
    assert check.check_official(CONTENT, ours - {"CP-9"}) == ["CP-9 is not in the official NIST list"]
