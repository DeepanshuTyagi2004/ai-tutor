import json
import os

import pytest
from test_course import add_concept, begin, place, progress, record, saved
from test_promotion import fails, ok, subject  # noqa: F401  (subject is a fixture)

from ai_tutor import course

READ = (
    "references/capstone.md, unless ## Capstone in roadmap.md has an Offered or "
    "Declined line and no Waiting line"
)


def set_capstone(folder, session, *ids, name="Shop"):
    return ok(
        folder, "capstone", "set", name, "--concepts", *ids, "--session", session
    )


def attempt_args(folder, session, source, integration, defence, more):
    (folder / source).write_text("work", encoding="utf-8")
    return [
        "capstone", "record", "--integration", integration, "--defence", defence,
        "--source", source, "--session", session, *more
    ]


def attempt(folder, session, source, integration="pass", defence="pass", *more):
    args = attempt_args(folder, session, source, integration, defence, more)
    return ok(folder, *args)


def refused(folder, session, source, *more):
    args = attempt_args(folder, session, source, "pass", "pass", more)
    before = (folder / "state.json").read_bytes()
    message = fails(folder, *args)
    assert (folder / "state.json").read_bytes() == before
    return message


def ready(folder):
    """Two concepts at their target, 2, and a capstone over them."""
    session = begin(folder, "a", "b")
    for id in ("a", "b"):
        ok(folder, "concept", "set-target", id, "2")
        place(folder, session, id, 2)
    set_capstone(folder, session, "a", "b")
    return session


def capstone(folder):
    return ok(folder, "status")["capstone"]


def write(folder, state):
    (folder / "state.json").write_text(json.dumps(state), encoding="utf-8")


@pytest.mark.parametrize("ids", [["a"], ["a", "ghost"], ["a", "a"], ["a", "b", "a"]])
def test_a_capstone_needs_two_known_concepts(subject, ids):
    session = begin(subject, "a", "b")
    before = (subject / "state.json").read_bytes()
    fails(subject, "capstone", "set", "Shop", "--concepts", *ids, "--session", session)
    assert (subject / "state.json").read_bytes() == before


def test_setting_saves_the_record(subject):
    session = begin(subject, "a", "b")
    result = set_capstone(subject, session, "a", "b")
    assert saved(subject)["capstone"] == {
        "name": "Shop", "concepts": ["a", "b"], "set": session, "attempts": [],
    }
    assert result["capstone"] == progress_capstone(subject)


def progress_capstone(folder):
    text = (folder / "course" / "progress.js").read_text("ascii")
    return json.loads(text.split("window.PROGRESS = ", 1)[1][:-2]).get("capstone")


def test_only_the_latest_session_is_used(subject):
    old = ready(subject)
    ok(subject, "session", "new")
    assert "latest session" in refused(subject, old, "work.md")
    before = (subject / "state.json").read_bytes()
    message = fails(
        subject, "capstone", "set", "New", "--concepts", "a", "b", "--session", old
    )
    assert "latest session" in message
    assert (subject / "state.json").read_bytes() == before


@pytest.mark.parametrize("name", ["", "   "])
def test_a_capstone_needs_a_name(subject, name):
    session = begin(subject, "a", "b")
    before = (subject / "state.json").read_bytes()
    message = fails(
        subject, "capstone", "set", name, "--concepts", "a", "b", "--session", session
    )
    assert "name" in message
    assert (subject / "state.json").read_bytes() == before


def test_it_is_ready_only_when_every_concept_is_at_target(subject):
    session = begin(subject, "a", "b", "c")
    place(subject, session, "a", 2)
    set_capstone(subject, session, "a", "b", "c")
    ok(subject, "concept", "set-target", "a", "2")
    found = capstone(subject)
    assert found == {
        "name": "Shop", "concepts": ["a", "b", "c"], "ready": False,
        "passed": False, "missing": ["b", "c"], "attempts": 0,
    }
    assert progress_capstone(subject) == found
    message = refused(subject, session, "work.md")
    assert "'b'" in message and "'c'" in message


def test_no_capstone_set_is_no_attempt(subject):
    session = begin(subject, "a", "b")
    assert "capstone set" in refused(subject, session, "work.md")


@pytest.mark.parametrize("integration, defence, more", [
    ("pass", "partial", ()),
    ("fail", "pass", ()),
    ("pass", "pass", ("--assisted",)),
])
def test_a_pass_needs_both_results_and_no_help(subject, integration, defence, more):
    session = ready(subject)
    result = attempt(subject, session, "first.md", integration, defence, *more)
    assert result["passed"] is False
    assert capstone(subject)["passed"] is False
    assert capstone(subject)["read"] == READ
    assert attempt(subject, session, "second.md")["passed"] is True
    assert capstone(subject) == {
        "name": "Shop", "concepts": ["a", "b"], "ready": True, "passed": True,
        "missing": [], "attempts": 2,
    }
    assert saved(subject)["capstone"]["attempts"][0] == {
        "integration": integration, "defence": defence, "assisted": bool(more),
        "passed": False, "source": "first.md", "date": "2026-12-26",
        "session": session,
    }


def test_a_wrong_result_is_refused(subject):
    session = ready(subject)
    args = attempt_args(subject, session, "work.md", "great", "pass", ())
    assert "pass, partial, fail" in fails(subject, *args)


def test_a_source_passes_once(subject):
    session = ready(subject)
    attempt(subject, session, "review.md", "fail", "fail")
    # A corrected review records the same source again, as a pass.
    assert attempt(subject, session, "review.md")["passed"] is True
    assert "review.md" in refused(subject, session, "review.md")


@pytest.mark.parametrize("first, again, wanted", [
    (("--assisted",), (), "with --assisted"),
    ((), ("--assisted",), "without --assisted"),
])
def test_a_source_keeps_its_assisted_status(subject, first, again, wanted):
    session = ready(subject)
    attempt(subject, session, "review.md", "fail", "fail", *first)
    said = refused(subject, session, "review.md", *again)
    assert wanted in said
    # An attempt recorded as unaided is never to be run again as unaided.
    assert ("Run this again" in said) == bool(first)
    assert "new review file" in said
    attempt(subject, session, "review.md", "fail", "fail", *first)


@pytest.mark.parametrize("first, again", [(("--assisted",), ()), ((), ("--assisted",))])
def test_another_spelling_keeps_the_assisted_status(subject, first, again):
    session = ready(subject)
    attempt(subject, session, "review.md", "fail", "fail", *first)
    try:
        os.link(str(subject / "review.md"), str(subject / "other.md"))
    except OSError:
        pytest.skip("hard links are not allowed here")
    args = attempt_args(subject, session, "other.md", "pass", "pass", again)
    assert "assisted" in fails(subject, *args)
    attempt(subject, session, "other.md", "fail", "fail", *first)


def test_a_source_that_is_gone_is_no_error(subject):
    session = ready(subject)
    attempt(subject, session, "first.md", "fail", "fail", "--assisted")
    (subject / "first.md").unlink()
    assert attempt(subject, session, "second.md")["passed"] is True


def test_validate_names_a_missing_capstone_source(subject):
    session = ready(subject)
    attempt(subject, session, "first.md", "fail", "fail")
    assert ok(subject, "validate")["valid"] is True
    (subject / "first.md").unlink()
    problems = ok(subject, "validate")["problems"]
    assert any("Capstone attempt 1" in p and "first.md" in p for p in problems)


def test_a_passed_capstone_takes_no_new_attempt(subject):
    session = ready(subject)
    attempt(subject, session, "first.md")
    assert "already passed" in refused(subject, session, "second.md")


def test_it_can_be_replaced_until_an_attempt(subject):
    session = ready(subject)
    set_capstone(subject, session, "b", "a", name="Other")
    assert capstone(subject)["name"] == "Other"
    attempt(subject, session, "first.md", "fail", "fail")
    before = (subject / "state.json").read_bytes()
    message = fails(
        subject, "capstone", "set", "Third", "--concepts", "a", "b",
        "--session", session,
    )
    assert "attempt" in message
    assert (subject / "state.json").read_bytes() == before


def test_a_capstone_changes_no_level(subject):
    session = ready(subject)
    before = saved(subject)
    attempt(subject, session, "first.md", "fail", "fail")
    attempt(subject, session, "second.md")
    after = saved(subject)
    for key in ("concepts", "evidence"):
        assert after[key] == before[key]


def test_a_passed_capstone_stays_passed_when_a_target_rises(subject):
    session = ready(subject)
    attempt(subject, session, "first.md")
    ok(subject, "concept", "set-target", "a", "3")
    found = capstone(subject)
    assert found["passed"] is True and found["ready"] is False
    assert found["missing"] == ["a"] and "read" not in found


def test_an_unpassed_capstone_is_no_longer_ready_when_a_target_rises(subject):
    session = ready(subject)
    ok(subject, "concept", "set-target", "a", "3")
    assert capstone(subject)["ready"] is False
    assert "read" not in capstone(subject)
    refused(subject, session, "work.md")


def _without(key):
    def damage(found):
        del found[key]
        return found
    return damage


def _with(**changes):
    return lambda found: dict(found, **changes)


GOOD_ATTEMPT = {
    "integration": "pass", "defence": "pass", "assisted": False, "passed": True,
    "source": "first.md", "date": "2026-12-26", "session": "2026-12-26-1",
}


@pytest.mark.parametrize("damage", [
    lambda found: [],
    lambda found: None,
    _without("name"),
    _without("attempts"),
    _with(attempts="none"),
    _with(attempts=["junk"]),
    _with(attempts=[dict(GOOD_ATTEMPT, defence="partial")]),
    _with(attempts=[dict(GOOD_ATTEMPT, assisted="no", passed=False)]),
    _with(attempts=[dict(GOOD_ATTEMPT, source=5)]),
    _with(attempts=[dict(GOOD_ATTEMPT, date="26-12-2026")]),
    _with(attempts=[dict(GOOD_ATTEMPT, session="yesterday")]),
    _with(concepts=["a"]),
    _with(concepts=["a", "ghost"]),
    _with(concepts=[["a"], "b"]),
    _with(set="yesterday"),
])
def test_a_damaged_capstone_is_reported_and_blocks_nothing(subject, damage):
    session = ready(subject)
    state = saved(subject)
    state["capstone"] = damage(state["capstone"])
    write(subject, state)

    assert "apstone" in " ".join(ok(subject, "validate")["problems"])
    status = ok(subject, "status")
    assert "capstone" not in status
    assert "apstone" in " ".join(status["warnings"])
    result = record(subject, session, "a", "recall", "pass", "answer.md")
    assert "progress_warning" not in result
    assert progress_capstone(subject) is None and set(progress(subject)) == {"a", "b"}
    assert saved(subject)["capstone"] == state["capstone"]  # kept as it was
    assert "damaged" in refused(subject, session, "work.md")
    message = fails(
        subject, "capstone", "set", "New", "--concepts", "a", "b",
        "--session", session,
    )
    assert "damaged" in message


@pytest.mark.parametrize("change", ["set", "attempt"])
def test_validate_names_an_unknown_session_in_a_capstone(subject, change):
    session = ready(subject)
    attempt(subject, session, "first.md", "fail", "fail")
    state = saved(subject)
    found = state["capstone"]
    if change == "set":
        found["set"] = "2020-01-01-1"
    else:
        found["attempts"][0]["session"] = "2020-01-01-1"
    write(subject, state)
    problems = ok(subject, "validate")["problems"]
    assert any("apstone" in p and "2020-01-01-1" in p for p in problems)


def test_promote_works_beside_a_damaged_capstone(subject):
    session = ready(subject)
    add_concept(subject, "c")
    state = saved(subject)
    state["capstone"]["concepts"] = ["a"]
    write(subject, state)
    record(subject, session, "c", "test", "pass", "c.md", "--level", "1")
    result = ok(subject, "promote", "c", "--session", session)
    assert "capstone" not in result
    assert saved(subject)["concepts"]["c"]["level"] == 1
    assert saved(subject)["capstone"] == state["capstone"]  # kept as it was


def test_a_damaged_concept_is_missing_from_a_capstone(subject):
    ready(subject)
    state = saved(subject)
    state["concepts"]["a"]["level"] = "two"
    write(subject, state)
    assert capstone(subject)["missing"] == ["a"]
    assert course.update(subject) is None
    assert progress_capstone(subject)["missing"] == ["a"]


def test_no_capstone_no_key(subject):
    session = begin(subject, "a")
    record(subject, session, "a", "test", "pass", "test.md", "--level", "1")
    assert "capstone" not in ok(subject, "promote", "a", "--session", session)
    assert "capstone" not in ok(subject, "status")
    assert "capstone" not in saved(subject)
    assert progress_capstone(subject) is None


def test_promote_says_when_the_capstone_becomes_ready(subject):
    session = begin(subject, "a")
    add_concept(subject, "b")
    for id in ("a", "b"):
        ok(subject, "concept", "set-target", id, "1")
    set_capstone(subject, session, "a", "b")
    results = []
    for id in ("a", "b"):
        record(
            subject, session, id, "test", "pass", id + ".md", "--level", "1"
        )
        results.append(ok(subject, "promote", id, "--session", session))
    assert "capstone" not in results[0]
    assert results[1]["capstone"] == dict(capstone(subject))
    assert results[1]["capstone"]["read"] == READ
    assert "read" not in progress_capstone(subject)
