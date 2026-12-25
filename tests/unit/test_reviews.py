import json
from datetime import date, timedelta

import pytest

from test_promotion import (  # also puts the scripts folder on sys.path
    DAY, add, concept, evidence, fails, ok, promote, rules, run, s, start,
    TutorError, at_level, new_state, refused, store, subject,
)

TODAY = date(2027, 3, 1)


def due_state(level=2, step=0, due=TODAY):
    state = at_level(level)
    concept(state)["review_step"] = step
    concept(state)["due"] = due.isoformat()
    return state


def review(state, result="pass", source="reviews/1.md", today=TODAY):
    session = state["sessions"][-1]
    return rules.review(state, "caching", result, source, session, today)


def after(days):
    return (TODAY + timedelta(days=days)).isoformat()


@pytest.mark.parametrize(
    "step,new_step,days", [(0, 1, 7), (1, 2, 21), (2, 3, 60), (3, 3, 60)]
)
def test_pass_moves_forward(step, new_step, days):
    state = due_state(step=step)
    review(state)
    assert concept(state)["level"] == 2
    assert concept(state)["review_step"] == new_step
    assert concept(state)["due"] == after(days)


@pytest.mark.parametrize("step,days", [(0, 2), (1, 7), (2, 21), (3, 60)])
def test_partial_repeats_current_interval(step, days):
    state = due_state(step=step)
    level_session = concept(state)["level_session"]
    review(state, "partial")
    assert concept(state)["level"] == 2
    assert concept(state)["level_session"] == level_session
    assert concept(state)["review_step"] == step
    assert concept(state)["due"] == after(days)


def test_fail_drops_level_and_resets():
    state = due_state(level=3, step=2)
    review(state, "fail")
    assert concept(state)["level"] == 2
    assert concept(state)["level_session"] == state["sessions"][-1]
    assert concept(state)["review_step"] == 0
    assert concept(state)["due"] == after(2)


def test_fail_from_level_1_clears_due():
    state = due_state(level=1)
    review(state, "fail")
    assert concept(state)["level"] == 0
    assert concept(state)["due"] is None
    with pytest.raises(TutorError, match="no review"):
        review(state)
    add(state, "recall", 8)
    promote(state)
    assert concept(state)["review_step"] == 0
    assert concept(state)["due"] is not None


def test_old_evidence_cannot_undo_a_failed_review():
    state = due_state(level=2)
    add(state, "assignment", 1)
    add(state, "recall", 2)
    review(state, "fail")
    assert concept(state)["level"] == 1
    refused(state)
    add(state, "exercise", 8)
    promote(state)  # to 2, on new work
    refused(state)  # the old assignment and recall stay unusable
    add(state, "assignment", 7)
    add(state, "recall", 8)
    promote(state)
    assert concept(state)["level"] == 3


def test_old_evidence_is_ignored_by_the_look_ahead():
    state = due_state(level=1)
    add(state, "assignment", 1)  # if counted, the first recall would be spent
    review(state, "fail")
    first = add(state, "recall", 8)
    second = add(state, "recall", 7)
    add(state, "exercise", 7)
    add(state, "assignment", 7)
    promote(state)
    by_id = {e["id"]: e["used_for_level"] for e in state["evidence"]}
    assert (by_id[first], by_id[second]) == (None, 1)


def test_level_4_needs_work_after_the_failed_review():
    state = due_state(level=4)
    review(state, "fail")
    assert concept(state)["level"] == 3
    add(state, "assignment", 8, variant=True)
    add(state, "defence", 8)
    refused(state)  # same session as the level change


def test_passed_review_counts_as_recall():
    state = due_state(level=2)
    add(state, "assignment", 1)
    evidence_id = review(state)
    record = state["evidence"][-1]
    assert record["id"] == evidence_id
    assert record["kind"] == "recall"
    assert record["due_review"] is True
    assert record["assisted"] is False
    promote(state)
    assert concept(state)["level"] == 3


def test_review_is_not_blocked_by_an_earlier_pass_from_the_same_source():
    state = due_state()
    review(state)
    concept(state)["due"] = TODAY.isoformat()
    review(state)
    assert len([e for e in state["evidence"] if e["due_review"]]) == 2
    with pytest.raises(TutorError, match="new source file"):
        rules.add_evidence(
            state, "caching", "recall", "pass", "reviews/1.md", s(8), DAY
        )


def assert_unchanged_after(state, match, action):
    before = json.dumps(state, sort_keys=True)
    with pytest.raises(TutorError, match=match):
        action()
    assert json.dumps(state, sort_keys=True) == before


def test_review_before_due_date_is_refused():
    state = due_state(due=TODAY + timedelta(days=1))
    assert_unchanged_after(state, "not due", lambda: review(state))


def test_review_needs_latest_session_and_known_result():
    state = due_state()
    assert_unchanged_after(
        state,
        "latest session",
        lambda: rules.review(state, "caching", "pass", "r.md", s(1), TODAY),
    )
    assert_unchanged_after(state, "result", lambda: review(state, "great"))


@pytest.mark.parametrize(
    "field,value", [("due", "soon"), ("review_step", "1"), ("level", None)]
)
def test_review_of_a_hand_edited_concept_is_refused(field, value):
    state = due_state()
    concept(state)[field] = value
    assert_unchanged_after(state, field, lambda: review(state))


def test_place_needs_the_latest_session():
    state = new_state()
    assert_unchanged_after(
        state,
        "latest session",
        lambda: rules.place(state, "caching", 1, "p.md", s(1), DAY),
    )


# --- status ---------------------------------------------------------------


def need(state, id, requires=(), target=3, level=0):
    rules.add_concept(state, id, id, "sd", requires=requires, target=target)
    state["concepts"][id]["level"] = level
    if level:
        state["concepts"][id]["level_session"] = state["sessions"][-1]
        state["concepts"][id]["due"] = after(30)


def test_available_needs_prerequisites():
    state = new_state()
    need(state, "low", level=1)
    need(state, "two", level=2)
    need(state, "done", target=1, level=1)
    need(state, "a", requires=["low"])
    need(state, "b", requires=["two"])
    need(state, "c", requires=["done"])
    need(state, "d", requires=["two", "low"])
    result = rules.status(state, TODAY)
    assert result["available"] == ["caching", "low", "two", "b", "c"]
    assert result["warnings"] == []
    assert result["concepts"]["a"]["promotion_gap"] == ["one passed recall"]


@pytest.mark.parametrize("started", ["level", "evidence"])
def test_started_concept_stays_open_with_warning_when_prerequisite_drops(started):
    state = new_state()
    need(state, "base", level=1)
    need(state, "top", requires=["base"], level=1 if started == "level" else 0)
    if started == "evidence":
        rules.add_evidence(state, "top", "recall", "fail", "t.md", s(5), DAY)
    result = rules.status(state, TODAY)
    assert "top" in result["available"]
    assert len(result["warnings"]) == 1
    assert "'top'" in result["warnings"][0] and "'base'" in result["warnings"][0]


def test_overdue_reviews_show_three_oldest():
    state = new_state()
    for n in range(12):
        need(state, "c%02d" % n, level=1)
        state["concepts"]["c%02d" % n]["due"] = after(-n)
    need(state, "future", level=1)
    result = rules.status(state, TODAY)
    assert [d["concept"] for d in result["due_now"]] == ["c11", "c10", "c09"]
    assert result["due_now"][0]["due"] == after(-11)
    assert result["due_total"] == 12


def test_status_does_not_change_the_state():
    state = due_state()
    before = json.dumps(state, sort_keys=True)
    rules.status(state, TODAY)
    rules.validate(state)
    assert json.dumps(state, sort_keys=True) == before


# --- validate -------------------------------------------------------------


def test_validate_accepts_a_state_built_by_the_rules():
    state = due_state(level=4)
    review(state, "fail")
    assert rules.validate(state) == []


def test_validate_reports_missing_source_unknown_concept_and_loop():
    state = due_state()
    need(state, "other", requires=["caching"])
    concept(state)["requires"] = ["other", "ghost"]
    state["evidence"][0]["concept"] = "nobody"
    text = "\n".join(rules.validate(state))
    assert "loop" in text and "'ghost'" in text and "'nobody'" in text
    assert text.count("loop") == 1


BROKEN = [
    lambda st: st["sessions"].append("yesterday"),
    lambda st: st["sessions"].append(["x"]),
    lambda st: st["sessions"].append("2027-13-40-1"),
    lambda st: st["sessions"].append(st["sessions"][0]),
    lambda st: concept(st).update(due="soon"),
    lambda st: concept(st).update(due=5),
    lambda st: concept(st).update(due=None),
    lambda st: concept(st).update(level="2"),
    lambda st: concept(st).update(target=9),
    lambda st: concept(st).update(requires=[["x"]]),
    lambda st: concept(st).update(level_session=["x"]),
    lambda st: concept(st).update(level_session="2020-01-01-1"),
    lambda st: concept(st).update(review_step=7),
    lambda st: concept(st).update(misconceptions=None),
    lambda st: concept(st).pop("name"),
    lambda st: st["concepts"].update(junk=3),
    lambda st: st["evidence"].append("junk"),
    lambda st: st["evidence"][0].pop("result"),
    lambda st: st["evidence"][0].update(date="x"),
    lambda st: st["evidence"][0].update(session="nope"),
    lambda st: st["evidence"][0].update(id="first"),
    lambda st: st["evidence"][0].update(concept=["x"]),
    lambda st: st["evidence"].append(dict(st["evidence"][0])),
]


@pytest.mark.parametrize("damage", BROKEN)
def test_hand_edits_are_reported_without_a_traceback(damage):
    state = due_state()
    damage(state)
    assert rules.validate(state)
    result = rules.status(state, TODAY)
    assert result["warnings"]
    json.dumps(result)


def test_validate_reports_every_problem():
    state = due_state()
    concept(state)["due"] = "soon"
    state["sessions"].insert(0, "yesterday")
    state["evidence"][0]["date"] = "x"
    assert len(rules.validate(state)) == 3


# --- misconceptions -------------------------------------------------------


def test_duplicate_misconception_is_kept_once():
    state = new_state()
    rules.add_misconception(state, "caching", "Cache is durable")
    rules.add_misconception(state, "caching", "  Cache is durable ")
    assert concept(state)["misconceptions"] == ["Cache is durable"]
    rules.resolve_misconception(state, "caching", "Cache is durable")
    assert concept(state)["misconceptions"] == []
    with pytest.raises(TutorError):
        rules.resolve_misconception(state, "caching", "Cache is durable")
    with pytest.raises(TutorError):
        rules.add_misconception(state, "caching", "  ")


# --- commands -------------------------------------------------------------


def test_review_status_and_misconception_commands(subject, monkeypatch):
    monkeypatch.setenv("AI_TUTOR_TODAY", "2027-01-01")
    session = start(subject)
    (subject / "r.md").write_text("x", encoding="utf-8")
    ok(subject, "place", "caching", "1", "--source", "r.md", "--session", session)
    args = ["review", "caching", "--result", "pass", "--source", "r.md"]
    assert "not due" in fails(subject, *args, "--session", session)

    monkeypatch.setenv("AI_TUTOR_TODAY", "2027-01-03")
    session = ok(subject, "session", "new")["session"]
    assert ok(subject, "status")["due_total"] == 1
    assert ok(subject, *args, "--session", session) == {
        "concept": "caching",
        "evidence": "e2",
        "result": "pass",
        "level": 1,
        "review_step": 1,
        "due": "2027-01-10",
    }
    added = ok(subject, "misconception", "add", "caching", "Durable")
    assert added["misconceptions"] == ["Durable"]
    gone = ok(subject, "misconception", "resolve", "caching", "Durable")
    assert gone["misconceptions"] == []


def test_validate_command_reports_all_problems_and_changes_nothing(subject):
    session = start(subject)
    for name in ("a.md", "b.md"):
        (subject / name).write_text("x", encoding="utf-8")
        ok(subject, *evidence(subject, session, name))
    assert ok(subject, "validate") == {"valid": True, "problems": []}
    (subject / "a.md").unlink()
    path = subject / "state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    state["evidence"][1]["source"] = "../outside.md"
    state["sessions"].append("junk")
    path.write_text(json.dumps(state), encoding="utf-8")
    before = path.read_bytes()
    result = ok(subject, "validate")
    assert path.read_bytes() == before
    assert result["valid"] is False
    text = "\n".join(result["problems"])
    assert len(result["problems"]) == 3
    assert "a.md" in text and "outside.md" in text and "junk" in text


def test_assisted_variant_and_repeated_requires_flags(subject):
    session = start(subject)
    for id in ("http", "tcp"):
        ok(subject, "concept", "add", id, "--name", id, "--specialist", "sd")
    added = ok(
        subject, "concept", "add", "cdn", "--name", "CDN", "--specialist", "sd",
        "--requires", "caching", "--requires", "http", "tcp",
    )
    assert added["requires"] == ["caching", "http", "tcp"]
    (subject / "w.md").write_text("x", encoding="utf-8")
    args = evidence(subject, session, "w.md", kind="assignment")
    result = ok(subject, *args, "--assisted", "--variant", "--level", "4")
    assert (result["assisted"], result["variant"]) == (True, True)
    stored = store.load(subject)["evidence"][0]
    assert (stored["assisted"], stored["variant"]) == (True, True)


@pytest.mark.parametrize("level,warned", [(1, True), (3, False), (4, False)])
def test_prerequisite_warning_only_below_target_and_true_if_never_met(level, warned):
    state = new_state()
    need(state, "base")  # never met
    need(state, "top", requires=["base"], level=level)
    warnings = rules.status(state, TODAY)["warnings"]
    assert bool(warnings) == warned
    for warning in warnings:
        assert "not met" in warning and "no longer" not in warning
