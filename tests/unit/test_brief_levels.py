"""An assignment counts only up to the level its brief was set at."""
import itertools

import pytest

from test_promotion import (  # also puts the scripts folder on sys.path
    add, at_level, concept, evidence, exam, fails, ok, promote, refused, start,
    subject, used,
)
from ai_tutor import rules, store
from ai_tutor.store import TutorError


def old(state, record):
    """Make a record look as it did before levels were stored."""
    for e in state["evidence"]:
        if e["id"] == record:
            del e["level"]


@pytest.mark.parametrize("stored", [True, False], ids=["level-2", "old-record"])
def test_a_level_2_assignment_never_supports_level_3(stored):
    state = at_level(2)
    work = add(state, "assignment", 3, level=2)
    if not stored:
        old(state, work)
    exam(state, 3, 4)
    gap = refused(state)
    assert work in gap and "level 2" in gap and "lower" in gap


def test_an_old_record_still_supports_level_2():
    state = at_level(1)
    work = add(state, "assignment", 3)
    old(state, work)
    exam(state, 2, 3)
    assert promote(state) == 2
    assert used(state)[work] == 2


@pytest.mark.parametrize("order", list(itertools.permutations([2, 3, 4])))
def test_mixed_levels_in_any_order(order):
    state = at_level(1)
    made = {level: add(state, "assignment", 3, level=level) for level in order}
    exam(state, 2, 4)
    exam(state, 3, 4)
    assert [promote(state), promote(state)] == [2, 3]
    # The lowest level that is enough goes first, and the rest are kept.
    assert used(state)[made[2]] == 2
    assert used(state)[made[3]] == 3
    assert used(state)[made[4]] is None


@pytest.mark.parametrize("order", [(3, 4), (4, 3)])
def test_level_2_spends_the_lower_of_two_useful_records(order):
    state = at_level(1)
    made = {level: add(state, "assignment", 1, level=level) for level in order}
    exam(state, 2, 3)
    assert promote(state) == 2
    assert used(state) [made[3]] == 2 and used(state)[made[4]] is None


def test_level_4_needs_a_level_4_brief_as_well_as_a_variant():
    state = at_level(3)
    low = add(state, "assignment", 3, variant=True, level=3)
    exam(state, 4, 4)
    gap = refused(state)
    assert low in gap and "level 3" in gap
    add(state, "assignment", 4, level=4)  # not a variant
    assert "variant" in refused(state)
    work = add(state, "assignment", 4, variant=True, level=4)
    exam(state, 4, 5)
    assert promote(state) == 4
    assert used(state)[work] == 4 and used(state)[low] is None


@pytest.mark.parametrize("level", [None, 0, 1, 5, "3", True])
def test_an_assignment_needs_a_level_from_2_to_4(level):
    state = at_level(2)
    count = len(state["evidence"])
    with pytest.raises(TutorError, match="2, 3 or 4"):
        rules.add_evidence(
            state, "caching", "assignment", "pass", "a.md", state["sessions"][0],
            rules.date(2026, 12, 26), level=level,
        )
    assert len(state["evidence"]) == count


@pytest.mark.parametrize("kind", ["recall", "exercise", "defence"])
def test_other_kinds_take_no_level(kind):
    state = at_level(2)
    with pytest.raises(TutorError, match="only for an assignment or a test"):
        add(state, kind, 1, level=3)


@pytest.mark.parametrize(
    "kind,level,used_for,expected",
    [
        ("assignment", 1, None, "bad level"),
        ("assignment", 5, None, "bad level"),
        ("assignment", "3", None, "bad level"),
        ("assignment", None, None, "bad level"),
        ("recall", 3, None, "only for an assignment or a test"),
        ("assignment", 2, 3, "set at level 2"),
        ("assignment", "absent", 3, "set at level 2"),
        ("assignment", 3, 4, "set at level 3"),
        ("assignment", "absent", 2, None),
        ("assignment", 4, 3, None),
    ],
)
def test_validate_checks_the_level(kind, level, used_for, expected):
    state = at_level(0)
    add(state, kind, 1)
    record = state["evidence"][-1]
    if level == "absent":
        record.pop("level", None)
    else:
        record["level"] = level
    record["used_for_level"] = used_for
    found = [p for p in rules.validate(state) if record["id"] in p]
    assert (expected in found[0]) if expected else not found


def test_a_damaged_level_counts_for_nothing():
    state = at_level(1)
    work = add(state, "assignment", 3)
    state["evidence"][-1]["level"] = "4"
    assert refused(state) and used(state)[work] is None
    assert concept(state)["level"] == 1


def test_the_command_requires_and_stores_the_level(subject):
    session = start(subject)
    args = evidence(subject, session, "review.md", kind="assignment")
    assert "--level" in fails(subject, *args)
    assert "2, 3 or 4" in fails(subject, *args, "--level", "5")
    recall = evidence(subject, session, "review.md")
    assert "only for an assignment or a test" in fails(subject, *recall, "--level", "2")
    assert ok(subject, *args, "--level", "2")["level"] == 2
    assert store.load(subject)["evidence"][0]["level"] == 2
    assert "level" not in ok(subject, *recall)
