"""Practice is not enough: a level rises only after a passed level test."""
import pytest

from test_promotion import (  # also puts the scripts folder on sys.path
    DAY, add, concept, evidence, exam, fails, ok, promote, refused, s,
    start, at_level, new_state, subject, used,
)
from ai_tutor import rules, store
from ai_tutor.store import TutorError


def ready(state):
    return rules.status(state, DAY)["concepts"]["caching"]["test_ready"]


def fail_due_review(state):
    concept(state)["due"] = DAY.isoformat()
    rules.review(state, "caching", "fail", "r/%d.md" % len(state["evidence"]),
                 state["sessions"][-1], DAY)


def with_practice(level, sessions=8):
    """At `level`, with the practice for the next one done in session 3."""
    state = at_level(level, sessions=sessions)
    if level == 1:
        add(state, "exercise", 3, assisted=True)
    if level == 2:
        add(state, "assignment", 3)
    if level == 3:
        add(state, "assignment", 3, variant=True)
    return state


@pytest.mark.parametrize("level", [0, 1, 2, 3])
def test_each_level_needs_its_test(level):
    state = with_practice(level)
    for kind in ("recall", "defence", "exercise"):
        add(state, kind, 4)
    gap = refused(state)
    assert "level %d test" % (level + 1) in gap and ready(state)
    record = exam(state, level + 1, 4)
    assert not ready(state)
    assert promote(state) == level + 1
    assert used(state)[record] == level + 1


@pytest.mark.parametrize("level", [1, 2, 3])
def test_a_test_without_practice_does_not_promote(level):
    state = at_level(level)
    exam(state, level + 1, 4)
    assert "practice first" in refused(state)
    assert not ready(state)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_a_test_before_its_practice_does_not_count(level):
    state = at_level(level)
    early = exam(state, level + 1, 4)
    add(state, "assignment", 3, variant=level == 3)
    assert early in refused(state)
    exam(state, level + 1, 5)
    assert promote(state) == level + 1
    assert used(state)[early] is None


def test_level_2_test_may_share_the_session_of_its_practice():
    state = at_level(1)
    add(state, "exercise", 8)
    exam(state, 2, 8)
    assert promote(state) == 2


@pytest.mark.parametrize("level", [2, 3])
def test_levels_3_and_4_need_a_later_session(level):
    state = with_practice(level, sessions=3)
    same = exam(state, level + 1, 3)
    gap = refused(state)
    assert same in gap and "later session" in gap and "next session" in gap
    assert ready(state)  # it may be taken in the next session
    store.new_session(state, DAY)
    assert "next session" not in refused(state)
    exam(state, level + 1, 4)
    assert promote(state) == level + 1
    assert used(state)[same] is None


@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_an_assisted_test_is_refused(level):
    state = new_state()
    with pytest.raises(TutorError, match="stopped"):
        exam(state, level, 1, assisted=True)
    assert state["evidence"] == []


@pytest.mark.parametrize("level", [None, 0, 5, "2", True])
def test_a_test_needs_a_level_from_1_to_4(level):
    state = new_state()
    with pytest.raises(TutorError, match="1, 2, 3 or 4"):
        rules.add_evidence(
            state, "caching", "test", "pass", "t.md", s(1), DAY, level=level
        )
    assert state["evidence"] == []


@pytest.mark.parametrize("level", [1, 2, 3])
def test_a_lower_test_never_supports_a_higher_level(level):
    state = with_practice(level)
    for lower in range(1, level + 1):
        exam(state, lower, 4)
    assert "level %d test" % (level + 1) in refused(state)


def test_the_lowest_sufficient_test_is_spent_first():
    state = new_state()
    high = exam(state, 2, 1)
    low = exam(state, 1, 1)
    promote(state)
    assert (used(state)[low], used(state)[high]) == (1, None)


@pytest.mark.parametrize("result", ["partial", "fail"])
def test_a_retake_needs_new_practice_and_a_later_session(result):
    state = with_practice(1, sessions=4)
    failed = exam(state, 2, 4, result=result)
    assert concept(state)["level"] == 1
    gap = refused(state)
    assert failed in gap and "new passed exercise or assignment" in gap
    assert not ready(state)

    early = exam(state, 2, 4)  # straight away
    add(state, "exercise", 4)  # recorded after it: too late for that test
    assert early in refused(state) and ready(state)
    same = exam(state, 2, 4)  # new practice, but the same session
    assert "later session" in refused(state)
    store.new_session(state, DAY)
    good = exam(state, 2, 5)
    assert promote(state) == 2
    assert used(state)[good] == 2
    assert used(state)[early] is None and used(state)[same] is None


def test_retake_practice_may_be_assisted_but_must_pass():
    state = with_practice(2)
    exam(state, 3, 4, result="fail")
    add(state, "exercise", 4, result="fail")
    late = exam(state, 3, 5)
    assert late in refused(state)
    add(state, "exercise", 5, assisted=True)
    exam(state, 3, 6)
    assert promote(state) == 3


def test_a_level_1_retake_needs_only_a_later_session():
    state = new_state(sessions=1)
    exam(state, 1, 1, result="fail")
    early = exam(state, 1, 1)
    assert early in refused(state)
    assert ready(state)
    store.new_session(state, DAY)
    exam(state, 1, 2)
    assert promote(state) == 1


def test_a_corrected_test_counts_as_that_test():
    """A wrong fail needs no retake, and keeps the session it was taken in."""
    state = with_practice(2, sessions=5)
    exam(state, 3, 4, result="fail", source="tests/1/review.md")
    store.new_session(state, DAY)
    fixed = exam(state, 3, 6, source="tests/1/review.md")
    assert promote(state) == 3
    assert used(state)[fixed] == 3


def test_a_correction_does_not_move_a_test_to_a_later_session():
    state = with_practice(2, sessions=3)
    exam(state, 3, 3, result="fail", source="tests/1/review.md")
    store.new_session(state, DAY)
    fixed = exam(state, 3, 4, source="tests/1/review.md")
    assert fixed in refused(state)


def test_a_corrected_test_keeps_its_level():
    state = new_state()
    exam(state, 1, 1, result="fail", source="t.md")
    with pytest.raises(TutorError, match="level 1"):
        exam(state, 2, 2, source="t.md")


def test_a_corrected_assignment_counts_from_the_first_review():
    state = at_level(2)
    add(state, "assignment", 3, result="fail")
    source = state["evidence"][-1]["source"]
    exam(state, 3, 4)
    rules.add_evidence(state, "caching", "assignment", "pass", source, s(5), DAY, level=3)
    assert promote(state) == 3


@pytest.mark.parametrize("level", [1, 2, 3])
def test_a_failed_review_between_practice_and_test_cancels_the_practice(level):
    state = with_practice(level)
    fail_due_review(state)
    assert concept(state)["level"] == level - 1
    exam(state, level, 8)
    if level > 1:  # getting the lost level back needs new practice as well
        assert "practice first" in refused(state)
        add(state, "exercise" if level == 2 else "assignment", 7)
        exam(state, level, 8)
    promote(state)
    exam(state, level + 1, 8)
    assert "practice first" in " ".join(rules.promotion_gap(state, "caching")) \
        or level == 1 and "practice first" in refused(state)


def test_a_correction_cannot_revive_work_from_before_a_failed_review():
    state = with_practice(2)
    exam(state, 3, 4, result="fail", source="t.md")
    fail_due_review(state)
    exam(state, 3, 8, source="t.md")
    exam(state, 2, 8, source="u.md")
    assert "practice first" in refused(state)


def test_one_source_covers_several_concepts():
    state = new_state()
    ids = ("caching", "cdn", "queues")
    for id in ids[1:]:
        rules.add_concept(state, id, id, "sd")
    for id, result in zip(ids, ("pass", "pass", "fail")):
        rules.add_evidence(state, id, "test", result, "t.md", s(1), DAY, level=1)
    for id in ids[:2]:
        assert rules.promote(state, id, s(5), DAY) == 1
    assert rules.promotion_gap(state, "queues")


def test_an_old_state_stays_valid_and_past_promotions_are_kept():
    state = new_state()
    add(state, "recall", 1)
    add(state, "assignment", 1)
    add(state, "recall", 2)
    for record, level in zip(state["evidence"], (1, 3, 3)):
        record["used_for_level"] = level
    concept(state).update(level=3, level_session=s(2), due="2027-01-01", target=4)
    assert rules.validate(state) == []
    result = rules.status(state, DAY)
    assert result["warnings"] == []
    assert result["concepts"]["caching"]["level"] == 3
    assert "practice first" in refused(state)
    assert list(used(state).values()) == [1, 3, 3]


@pytest.mark.parametrize(
    "change,expected",
    [
        ({"level": None}, "bad level"),
        ({"level": 5}, "bad level"),
        ({"level": "absent"}, "no level"),
        ({"assisted": True}, "assisted"),
        ({"used_for_level": 3}, "level 2"),
    ],
)
def test_validate_checks_test_records(change, expected):
    state = new_state()
    exam(state, 2, 1)
    record = state["evidence"][0]
    assert rules.validate(state) == []
    record.update(change)
    if record["level"] == "absent":
        del record["level"]
    assert expected in " ".join(rules.validate(state))


def test_the_commands(subject):
    session = start(subject)
    args = evidence(subject, session, "review.md", kind="test")
    assert "--level" in fails(subject, *args)
    assert "stopped" in fails(subject, *args, "--level", "1", "--assisted")
    assert ok(subject, "status")["concepts"]["caching"]["test_ready"] is True
    added = ok(subject, *args, "--level", "1")
    assert added["level"] == 1 and added["promotion_gap"] == []
    assert ok(subject, "promote", "caching", "--session", session)["level"] == 1
    assert ok(subject, "status")["concepts"]["caching"]["test_ready"] is False


def test_init_creates_the_tests_folder_and_works_without_it(subject):
    assert (subject / "tests").is_dir()
    (subject / "tests").rmdir()
    session = start(subject)
    ok(subject, *evidence(subject, session, "review.md", kind="test"), "--level", "1")
    assert ok(subject, "validate")["valid"]


def test_a_concept_added_before_any_session_has_a_gap():
    state = new_state(sessions=0)
    assert rules.promotion_gap(state, "caching") == [
        "a passed level 1 test (two or three recall questions)"
    ]
    assert ready(state)
