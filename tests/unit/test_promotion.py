import errno
import itertools
import json
import os
import random
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "tutor" / "scripts"
SCRIPT = SCRIPTS / "tutor.py"
sys.path.insert(0, str(SCRIPTS))

from ai_tutor import rules, store  # noqa: E402
from ai_tutor.store import TutorError  # noqa: E402

DAY = date(2026, 12, 26)
LATER = date(2027, 1, 10)


def new_state(sessions=5, target=3):
    state = {"schema": 1, "subject": "s", "concepts": {}, "evidence": [], "sessions": []}
    for _ in range(sessions):
        store.new_session(state, DAY)
    rules.add_concept(state, "caching", "Caching", "system-design", target=target)
    return state


def s(number):
    return "2026-12-26-%d" % number


def add(state, kind, session, result="pass", **flags):
    source = "work/%d.md" % len(state["evidence"])
    if kind == "assignment":  # by default, a brief high enough for what follows
        flags.setdefault("level", 4 if flags.get("variant") else 3)
    return rules.add_evidence(
        state, "caching", kind, result, source, s(session), DAY, **flags
    )


def promote(state):
    return rules.promote(state, "caching", state["sessions"][-1], DAY)


def concept(state):
    return state["concepts"]["caching"]


def used(state):
    return {e["id"]: e["used_for_level"] for e in state["evidence"]}


def refused(state):
    """Promotion fails, names every gap, and changes nothing."""
    before = json.dumps(state, sort_keys=True)
    gap = rules.promotion_gap(state, "caching")
    assert gap
    with pytest.raises(TutorError) as error:
        promote(state)
    for item in gap:
        assert item in str(error.value)
    assert json.dumps(state, sort_keys=True) == before
    return " ".join(gap)


def at_level(level, sessions=8, target=4):
    """Reach `level` by the rules. Level 3 is reached in session 2."""
    state = new_state(sessions=2, target=target)
    if level >= 1:
        add(state, "recall", 1)
        promote(state)
    if level >= 2:
        add(state, "exercise", 1)
        promote(state)
    if level >= 3:
        add(state, "assignment", 1)
        add(state, "recall", 2)
        promote(state)
    if level >= 4:
        store.new_session(state, DAY)
        add(state, "assignment", 3, variant=True)
        add(state, "defence", 3)
        promote(state)
    while len(state["sessions"]) < sessions:
        store.new_session(state, DAY)
    assert concept(state)["level"] == level
    return state


# --- concepts ------------------------------------------------------------


def test_add_concept_stores_the_fields():
    state = new_state()
    rules.add_concept(state, "cdn", "CDN", "system-design", requires=["caching", "caching"])
    assert state["concepts"]["cdn"] == {
        "name": "CDN",
        "specialist": "system-design",
        "requires": ["caching"],
        "level": 0,
        "target": 3,
        "level_session": None,
        "review_step": 0,
        "due": None,
        "misconceptions": [],
    }


def test_requires_unknown_concept_or_loop_is_refused():
    state = new_state()
    with pytest.raises(TutorError, match="nope"):
        rules.add_concept(state, "cdn", "CDN", "sd", requires=["nope"])
    with pytest.raises(TutorError, match="itself"):
        rules.add_concept(state, "cdn", "CDN", "sd", requires=["cdn"])
    assert list(state["concepts"]) == ["caching"]


@pytest.mark.parametrize(
    "id,name,specialist,target",
    [
        ("caching", "Again", "sd", 3),
        ("", "Name", "sd", 3),
        ("two words", "Name", "sd", 3),
        ("x", " ", "sd", 3),
        ("x", "Name", "", 3),
        ("x", "Name", "sd", 0),
        ("x", "Name", "sd", 5),
    ],
)
def test_add_concept_refuses_bad_values(id, name, specialist, target):
    state = new_state()
    with pytest.raises(TutorError):
        rules.add_concept(state, id, name, specialist, target=target)
    assert list(state["concepts"]) == ["caching"]


def test_set_target():
    state = new_state()
    rules.set_target(state, "caching", 4)
    assert concept(state)["target"] == 4
    for target in (0, 5):
        with pytest.raises(TutorError):
            rules.set_target(state, "caching", target)
    with pytest.raises(TutorError):
        rules.set_target(state, "nope", 2)


# --- promotion -----------------------------------------------------------


def test_level_1_needs_passed_recall():
    state = new_state()
    for kind in ("exercise", "assignment", "defence"):
        add(state, kind, 1)
    assert "recall" in refused(state)
    record = add(state, "recall", 1, assisted=True)
    assert rules.promotion_gap(state, "caching") == []
    assert promote(state) == 1
    assert used(state)[record] == 1
    assert concept(state)["level_session"] == s(5)


@pytest.mark.parametrize("kind", ["exercise", "assignment"])
def test_level_2_accepts_assisted_exercise_or_assignment(kind):
    state = at_level(1)
    add(state, "recall", 3)
    add(state, "defence", 3)
    refused(state)
    record = add(state, kind, 3, assisted=True)
    assert promote(state) == 2
    assert used(state)[record] == 2


def test_level_2_spends_the_record_least_useful_later():
    state = at_level(1)
    solo = add(state, "assignment", 3)
    exercise = add(state, "exercise", 3)
    promote(state)
    assert used(state)[solo] is None
    assert used(state)[exercise] == 2


@pytest.mark.parametrize("other", ["recall", "defence"])
def test_level_3_needs_unassisted_assignment_and_recall_or_defence(other):
    state = at_level(2)
    add(state, "assignment", 3, assisted=True)
    add(state, other, 4, assisted=True)
    add(state, "exercise", 4)
    gap = refused(state)
    assert "assignment" in gap and "recall or defence" in gap
    work = add(state, "assignment", 3)
    assert "recall or defence" in refused(state)
    talk = add(state, other, 4)
    assert promote(state) == 3
    assert used(state)[work] == 3 and used(state)[talk] == 3
    assert [v for v in used(state).values() if v == 3] == [3, 3]


def test_level_3_refuses_evidence_from_one_session():
    state = at_level(2)
    add(state, "assignment", 3)
    add(state, "recall", 3)
    add(state, "defence", 3)
    assert "different sessions" in refused(state)
    other = add(state, "defence", 4)
    assert promote(state) == 3
    assert used(state)[other] == 3


def test_level_4_needs_variant_assignment_and_defence():
    state = at_level(3)
    add(state, "assignment", 3)  # not a variant
    add(state, "assignment", 3, variant=True, assisted=True)
    add(state, "recall", 3, variant=True)
    add(state, "defence", 3, assisted=True)
    gap = refused(state)
    assert "variant" in gap and "defence" in gap
    work = add(state, "assignment", 3, variant=True)
    assert "defence" in refused(state)
    talk = add(state, "defence", 3)  # one session is enough here
    assert promote(state) == 4
    assert used(state)[work] == 4 and used(state)[talk] == 4


@pytest.mark.parametrize("session", [1, 2])
def test_level_4_refuses_evidence_from_level_3_session_or_earlier(session):
    state = at_level(3)
    assert concept(state)["level_session"] == s(2)
    add(state, "assignment", session, variant=True)
    add(state, "defence", session)
    gap = refused(state)
    assert "variant" in gap and "defence" in gap


def test_sessions_are_compared_by_position_not_text():
    state = at_level(3, sessions=10)  # "...-10" sorts before "...-2" as text
    add(state, "assignment", 10, variant=True)
    add(state, "defence", 10)
    assert promote(state) == 4


def test_promotion_needs_the_latest_session():
    """An older session would let earlier evidence count towards level 4."""
    state = new_state()
    add(state, "recall", 1)
    for session in (s(1), "2026-12-26-99"):
        with pytest.raises(TutorError):
            rules.promote(state, "caching", session, DAY)
    assert concept(state)["level"] == 0


def test_partial_and_fail_never_promote():
    for level in (0, 1, 2, 3):
        state = at_level(level)
        for result in ("partial", "fail"):
            for kind in ("recall", "exercise", "assignment", "defence"):
                add(state, kind, 3, result=result, variant=True)
                add(state, kind, 4, result=result, variant=True)
        refused(state)


def test_evidence_is_used_once():
    state = new_state()
    record = add(state, "recall", 1)
    promote(state)
    assert used(state)[record] == 1
    refused(state)
    assert concept(state)["level"] == 1


def test_one_work_is_recorded_as_a_pass_once():
    """Recording the same submission twice must not earn two promotions."""
    state = new_state()

    def record(kind, result):
        level = 3 if kind == "assignment" else None
        rules.add_evidence(
            state, "caching", kind, result, "review.md", s(1), DAY, level=level
        )

    record("assignment", "fail")
    record("assignment", "pass")
    with pytest.raises(TutorError, match="already"):
        record("assignment", "pass")
    record("defence", "pass")
    rules.add_concept(state, "cdn", "CDN", "sd")
    rules.add_evidence(
        state, "cdn", "assignment", "pass", "review.md", s(1), DAY, level=3
    )
    assert len(state["evidence"]) == 4


def test_levels_rise_one_at_a_time():
    state = new_state()
    add(state, "recall", 1)
    add(state, "exercise", 1)
    add(state, "assignment", 2)
    add(state, "recall", 3)
    assert [promote(state) for _ in range(3)] == [1, 2, 3]


@pytest.mark.parametrize("level,target", [(1, 1), (2, 1), (3, 3), (4, 4)])
def test_promotion_above_target_is_refused(level, target):
    state = at_level(level)
    rules.set_target(state, "caching", target)
    add(state, "exercise", 3)
    add(state, "assignment", 3, variant=True)
    add(state, "defence", 4)
    assert "target of %d" % target in refused(state)


def test_first_promotion_starts_reviews():
    state = new_state()
    add(state, "recall", 1)
    promote(state)
    assert concept(state)["review_step"] == 0
    assert concept(state)["due"] == "2026-12-28"


def test_later_promotion_keeps_review_date():
    state = at_level(1)
    concept(state)["review_step"] = 2
    add(state, "exercise", 3)
    rules.promote(state, "caching", state["sessions"][-1], LATER)
    assert concept(state)["review_step"] == 2
    assert concept(state)["due"] == "2026-12-28"


# --- placement -----------------------------------------------------------


@pytest.mark.parametrize("level", [0, 1, 2])
def test_place_allows_0_to_2_only(level):
    state = new_state()
    for bad in (-1, 3, 4):
        with pytest.raises(TutorError):
            rules.place(state, "caching", bad, "profile.md", s(5), DAY)
    assert state["evidence"] == [] and concept(state)["level"] == 0
    rules.place(state, "caching", level, "profile.md", s(5), DAY)
    assert concept(state)["level"] == level
    assert concept(state)["level_session"] == s(5)
    assert state["evidence"] == [
        {
            "id": "e1",
            "concept": "caching",
            "kind": "diagnostic",
            "result": "pass",
            "assisted": False,
            "variant": False,
            "due_review": False,
            "used_for_level": level or None,
            "source": "profile.md",
            "date": "2026-12-26",
            "session": s(5),
        }
    ]


def test_place_only_once_and_only_without_evidence():
    state = new_state()
    rules.place(state, "caching", 0, "profile.md", s(5), DAY)
    with pytest.raises(TutorError):
        rules.place(state, "caching", 2, "profile.md", s(5), DAY)

    state = new_state()
    add(state, "recall", 1, result="fail")
    with pytest.raises(TutorError):
        rules.place(state, "caching", 2, "profile.md", s(5), DAY)
    assert concept(state)["level"] == 0

    rules.add_concept(state, "later", "Added later", "sd")
    rules.place(state, "later", 2, "profile.md", s(5), DAY)
    assert state["concepts"]["later"]["level"] == 2


def test_place_at_level_1_starts_reviews():
    state = new_state()
    rules.place(state, "caching", 1, "profile.md", s(5), DAY)
    assert concept(state)["review_step"] == 0
    assert concept(state)["due"] == "2026-12-28"

    state = new_state()
    rules.place(state, "caching", 0, "profile.md", s(5), DAY)
    assert concept(state)["due"] is None


def test_diagnostic_never_supports_a_promotion():
    state = new_state()
    rules.place(state, "caching", 0, "profile.md", s(5), DAY)
    refused(state)


# --- evidence ------------------------------------------------------------


@pytest.mark.parametrize(
    "kind,result",
    [("diagnostic", "pass"), ("quiz", "pass"), ("recall", "passed")],
)
def test_evidence_add_refuses_diagnostic_kind(kind, result):
    state = new_state()
    with pytest.raises(TutorError):
        rules.add_evidence(state, "caching", kind, result, "a.md", s(1), DAY)
    assert state["evidence"] == []


def test_evidence_records_have_the_stored_fields():
    state = new_state()
    assert add(state, "assignment", 1, assisted=True, variant=True) == "e1"
    assert add(state, "recall", 2, result="partial") == "e2"
    assert state["evidence"][0] == {
        "id": "e1",
        "concept": "caching",
        "kind": "assignment",
        "result": "pass",
        "assisted": True,
        "variant": True,
        "due_review": False,
        "used_for_level": None,
        "source": "work/0.md",
        "date": "2026-12-26",
        "session": s(1),
        "level": 4,
    }
    assert "level" not in state["evidence"][1]


# --- commands ------------------------------------------------------------


@pytest.fixture
def subject(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_TUTOR_CONFIG", str(tmp_path / "config.json"))
    monkeypatch.setenv("AI_TUTOR_TODAY", "2026-12-26")
    root = tmp_path / "learning"
    root.mkdir()
    folder = store.init_subject(root, "System Design")
    (folder / "review.md").write_text("ok", encoding="utf-8")
    return folder


def run(folder, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT)] + list(args),
        cwd=str(folder),
        env=dict(os.environ),
        capture_output=True,
        encoding="utf-8",
    )


def ok(folder, *args):
    result = run(folder, *args)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def fails(folder, *args):
    before = (folder / "state.json").read_bytes()
    result = run(folder, *args)
    assert result.returncode == 1, result.stdout
    assert result.stdout == "" and "Traceback" not in result.stderr
    assert (folder / "state.json").read_bytes() == before
    return result.stderr


def start(folder):
    session = ok(folder, "session", "new")["session"]
    ok(folder, "concept", "add", "caching", "--name", "Caching", "--specialist", "sd")
    return session


def evidence(folder, session, source, kind="recall"):
    return [
        "evidence", "add", "caching", "--kind", kind, "--result", "pass",
        "--source", source, "--session", session,
    ]


def test_commands_report_what_changed(subject, tmp_path):
    session = ok(subject, "session", "new")["session"]
    added = ok(
        subject, "concept", "add", "http", "--name", "HTTP", "--specialist", "sd",
    )
    assert added["concept"] == "http" and added["level"] == 0 and added["target"] == 3
    added = ok(
        subject, "concept", "add", "caching", "--name", "Caching", "--specialist", "sd",
        "--requires", "http", "--target", "2",
    )
    assert added["requires"] == ["http"] and added["target"] == 2
    assert ok(subject, "concept", "set-target", "caching", "4")["target"] == 4

    placed = ok(
        subject, "place", "http", "1", "--source", "review.md", "--session", session
    )
    assert placed == {"concept": "http", "level": 1, "evidence": "e1", "due": "2026-12-28"}

    recorded = ok(tmp_path, *evidence(subject, session, "./review.md"), "--folder", str(subject))
    assert recorded == {
        "evidence": "e2", "concept": "caching", "kind": "recall", "result": "pass",
        "assisted": False, "variant": False, "promotion_gap": [],
    }
    assert store.load(subject)["evidence"][1]["source"] == "review.md"

    promoted = ok(subject, "promote", "caching", "--session", session)
    assert promoted == {
        "concept": "caching", "level": 1, "used_evidence": ["e2"], "due": "2026-12-28",
    }


def test_refusal_says_what_is_missing(subject):
    session = start(subject)
    error = fails(subject, "promote", "caching", "--session", session)
    gap = rules.promotion_gap(store.load(subject), "caching")
    assert gap
    for item in gap:
        assert item in error


def test_evidence_needs_known_session_and_existing_source(subject):
    session = start(subject)
    fails(subject, *evidence(subject, "2000-01-01-1", "review.md"))
    fails(subject, *evidence(subject, session, "missing.md"))
    fails(subject, "place", "caching", "1", "--source", "missing.md", "--session", session)
    fails(subject, "place", "caching", "1", "--source", "review.md", "--session", "nope")
    fails(subject, *evidence(subject, session, "review.md", kind="diagnostic"))
    args = evidence(subject, session, "review.md")
    args[2] = "unknown"
    assert "unknown" in fails(subject, *args)


def test_source_outside_folder_is_refused(subject):
    session = start(subject)
    secret = subject.parent / "secret.md"
    secret.write_text("secret", encoding="utf-8")
    sources = ["../secret.md", str(secret), str(subject / "review.md")]
    try:
        (subject / "link.md").symlink_to(secret)
        sources.append("link.md")
    except OSError as error:
        if error.errno not in (errno.EPERM, errno.EACCES) and getattr(
            error, "winerror", None
        ) != 1314:
            raise
    for source in sources:
        fails(subject, *evidence(subject, session, source))
        fails(subject, "place", "caching", "1", "--source", source, "--session", session)


# --- spending records without blocking a later level ------------------------


@pytest.mark.parametrize(
    "records",
    [
        [("recall", 1), ("recall", 2), ("exercise", 1), ("assignment", 2)],
        [("recall", 1), ("assignment", 1), ("assignment", 2), ("recall", 2)],
    ],
)
def test_earlier_levels_leave_enough_for_level_3(records):
    state = new_state(sessions=2)
    for kind, session in records:
        add(state, kind, session)
    assert [promote(state) for _ in range(3)] == [1, 2, 3]
    assert sorted(v for v in used(state).values() if v) == [1, 2, 3, 3]


def test_the_next_level_is_kept_when_level_3_is_out_of_reach():
    state = new_state()
    add(state, "recall", 1)
    add(state, "exercise", 1)
    assert [promote(state) for _ in range(2)] == [1, 2]
    refused(state)


def best_level(records):
    """The highest level up to 3 that any allocation of section 7 reaches.

    Tries every choice of records, without using anything from rules. A record
    is (kind, assisted, session, brief level); no brief level counts as 2.
    """
    numbered = list(enumerate(records))
    best = 0
    for one, record in numbered:
        if record[0] != "recall":
            continue
        best = max(best, 1)
        for two, record in numbered:
            if two == one or record[0] not in ("exercise", "assignment"):
                continue
            best = max(best, 2)
            rest = [r for n, r in numbered if n not in (one, two)]
            for first, second in itertools.permutations(rest, 2):
                if (
                    first[0] == "assignment"
                    and (first[3] or 2) >= 3
                    and second[0] in ("recall", "defence")
                    and not first[1]
                    and not second[1]
                    and first[2] != second[2]
                ):
                    return 3
    return best


def mixed_types(sessions):
    return [
        (kind, assisted, session, level)
        for kind in rules.KINDS
        for assisted in (False, True)
        for session in sessions
        for level in ((None, 2, 3, 4) if kind == "assignment" else (None,))
    ]


def test_promote_reaches_exactly_what_some_allocation_reaches():
    types = mixed_types((1, 2))
    cases = [c for size in range(4) for c in itertools.product(types, repeat=size)]
    # Longer histories leave more ways to spend the wrong record.
    chance = random.Random(0)
    wider = mixed_types((1, 2, 3))
    cases += [
        [chance.choice(wider) for _ in range(chance.randint(4, 8))]
        for _ in range(30000)
    ]
    empty = new_state(sessions=3)
    for records in cases:
        state = dict(
            empty,
            concepts={"caching": dict(concept(empty))},
            evidence=[],
        )
        for kind, assisted, session, level in records:
            add(state, kind, session, assisted=assisted)
            if level:
                state["evidence"][-1]["level"] = level
            else:  # a record saved before levels were recorded
                state["evidence"][-1].pop("level", None)
        while not rules.promotion_gap(state, "caching"):
            promote(state)
        assert concept(state)["level"] == best_level(records), records
        for e in state["evidence"]:  # no promotion used a brief set too low
            if e["kind"] == "assignment" and e["used_for_level"]:
                assert e.get("level", 2) >= e["used_for_level"]
