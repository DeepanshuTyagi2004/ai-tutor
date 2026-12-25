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


def record_then(state, id, kind, result, source, session, today, **flags):
    """add_evidence as it happened then, when `session` was the latest one."""
    sessions = state["sessions"]
    end = sessions.index(session) + 1 if session in sessions else len(sessions)
    later = sessions[end:]
    del sessions[end:]
    try:
        return rules.add_evidence(
            state, id, kind, result, source, session, today, **flags
        )
    finally:
        sessions.extend(later)


def add(state, kind, session, result="pass", **flags):
    source = "work/%d.md" % len(state["evidence"])
    if kind == "assignment":  # by default, a brief high enough for what follows
        flags.setdefault("level", 4 if flags.get("variant") else 3)
    return record_then(
        state, "caching", kind, result, source, s(session), DAY, **flags
    )


def exam(state, level, session, result="pass", source=None, **flags):
    source = source or "test/%d.md" % len(state["evidence"])
    return record_then(
        state, "caching", "test", result, source, s(session), DAY, level=level,
        **flags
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
        exam(state, 1, 1)
        promote(state)
    if level >= 2:
        add(state, "exercise", 1)
        exam(state, 2, 1)
        promote(state)
    if level >= 3:
        add(state, "assignment", 1)
        exam(state, 3, 2)
        promote(state)
    if level >= 4:
        store.new_session(state, DAY)
        store.new_session(state, DAY)
        add(state, "assignment", 3, variant=True)
        exam(state, 4, 4)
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


def test_level_1_needs_only_a_test():
    state = new_state()
    for kind in ("recall", "exercise", "assignment", "defence"):
        add(state, kind, 1)
    assert "level 1 test" in refused(state)
    record = exam(state, 1, 1)
    assert rules.promotion_gap(state, "caching") == []
    assert promote(state) == 1
    assert used(state)[record] == 1
    assert [v for v in used(state).values() if v] == [1]
    assert concept(state)["level_session"] == s(5)


@pytest.mark.parametrize("kind", ["exercise", "assignment"])
def test_level_2_accepts_assisted_exercise_or_assignment(kind):
    state = at_level(1)
    add(state, "recall", 3)
    add(state, "defence", 3)
    refused(state)
    record = add(state, kind, 3, assisted=True)
    test = exam(state, 2, 3)
    assert promote(state) == 2
    assert used(state)[record] == 2 and used(state)[test] == 2


def test_level_2_spends_the_record_least_useful_later():
    state = at_level(1)
    solo = add(state, "assignment", 3)
    exercise = add(state, "exercise", 3)
    exam(state, 2, 3)
    promote(state)
    assert used(state)[solo] is None
    assert used(state)[exercise] == 2


def test_level_3_needs_an_unassisted_assignment_and_a_test():
    state = at_level(2)
    add(state, "assignment", 3, assisted=True)
    add(state, "exercise", 3)
    assert "unassisted assignment" in refused(state)
    work = add(state, "assignment", 3)
    assert "level 3 test" in refused(state)
    test = exam(state, 3, 4)
    assert promote(state) == 3
    assert used(state)[work] == 3 and used(state)[test] == 3
    assert [v for v in used(state).values() if v == 3] == [3, 3]


def test_level_4_needs_a_variant_assignment_and_a_test():
    state = at_level(3)
    add(state, "assignment", 3)  # not a variant
    add(state, "assignment", 3, variant=True, assisted=True)
    add(state, "recall", 3, variant=True)
    exam(state, 4, 4)
    assert "variant" in refused(state)
    work = add(state, "assignment", 5, variant=True)
    assert "level 4 test" in refused(state)
    test = exam(state, 4, 6)
    assert promote(state) == 4
    assert used(state)[work] == 4 and used(state)[test] == 4


@pytest.mark.parametrize("session", [1, 2])
def test_level_4_refuses_work_from_level_3_session_or_earlier(session):
    state = at_level(3)
    assert concept(state)["level_session"] == s(2)
    add(state, "assignment", session, variant=True)
    exam(state, 4, 4)
    assert "variant" in refused(state)


def test_sessions_are_compared_by_position_not_text():
    state = at_level(3, sessions=10)  # "...-10" sorts before "...-2" as text
    add(state, "assignment", 9, variant=True)
    exam(state, 4, 10)
    assert promote(state) == 4


def test_promotion_needs_the_latest_session():
    """An older session would let earlier evidence count towards level 4."""
    state = new_state()
    exam(state, 1, 1)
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
            exam(state, level + 1, 4, result=result)
        refused(state)


def test_evidence_is_used_once():
    state = new_state()
    record = exam(state, 1, 1)
    promote(state)
    assert used(state)[record] == 1
    refused(state)
    assert concept(state)["level"] == 1


def test_one_work_is_recorded_as_a_pass_once():
    """Recording the same submission twice must not earn two promotions."""
    state = new_state()

    def record(kind, result):
        level = 3 if kind == "assignment" else None
        record_then(
            state, "caching", kind, result, "review.md", s(1), DAY, level=level
        )

    record("assignment", "fail")
    record("assignment", "pass")
    with pytest.raises(TutorError, match="already"):
        record("assignment", "pass")
    record("defence", "pass")
    rules.add_concept(state, "cdn", "CDN", "sd")
    record_then(
        state, "cdn", "assignment", "pass", "review.md", s(1), DAY, level=3
    )
    assert len(state["evidence"]) == 4


def test_levels_rise_one_at_a_time():
    state = new_state()
    exam(state, 1, 1)
    add(state, "exercise", 1)
    exam(state, 2, 1)
    add(state, "assignment", 2)
    exam(state, 3, 3)
    assert [promote(state) for _ in range(3)] == [1, 2, 3]


@pytest.mark.parametrize("level,target", [(1, 1), (2, 1), (3, 3), (4, 4)])
def test_promotion_above_target_is_refused(level, target):
    state = at_level(level)
    rules.set_target(state, "caching", target)
    add(state, "exercise", 3)
    add(state, "assignment", 3, variant=True)
    exam(state, 4, 4)
    assert "target of %d" % target in refused(state)


def test_first_promotion_starts_reviews():
    state = new_state()
    exam(state, 1, 1)
    promote(state)
    assert concept(state)["review_step"] == 0
    assert concept(state)["due"] == "2026-12-28"


def test_later_promotion_keeps_review_date():
    state = at_level(1)
    concept(state)["review_step"] = 2
    add(state, "exercise", 3)
    exam(state, 2, 3)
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

    args = evidence(subject, session, "./review.md", kind="test") + ["--level", "1"]
    recorded = ok(tmp_path, *args, "--folder", str(subject))
    assert recorded == {
        "evidence": "e2", "concept": "caching", "kind": "test", "result": "pass",
        "assisted": False, "variant": False, "promotion_gap": [], "level": 1,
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


def test_evidence_needs_the_latest_session(subject):
    old = start(subject)
    new = ok(subject, "session", "new")["session"]
    assert "latest session" in fails(subject, *evidence(subject, old, "review.md"))
    ok(subject, *evidence(subject, new, "review.md"))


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


def test_the_normal_path_reaches_level_4():
    """Spending practice and tests at one level never blocks the next one."""
    state = at_level(4)
    spent = [e["used_for_level"] for e in state["evidence"]]
    assert spent == [1, 2, 2, 3, 3, 4, 4]


def best_level(records):
    """The highest level any allocation of section 7 reaches.

    Tries every choice of records, without using anything from rules. A record
    is (kind, assisted, session, level); an assignment with no level counts as
    2, and a test with none is a failed one. Level 4 cannot be reached: level 3
    is reached in the latest session, so no work is from a later one.
    """
    numbered = list(enumerate(records))
    failed = [n for n, r in numbered if r[0] == "test" and r[3] is None]

    def counts(n, level):
        """Is record n a test that may support `level`?"""
        kind, assisted, session, tested = records[n]
        if kind != "test" or tested is None or tested < level:
            return False
        before = [f for f in failed if f < n]
        if not before:
            return True
        f = before[-1]
        return session > records[f][2] and (
            tested == 1
            or any(records[p][0] in ("exercise", "assignment") for p in range(f + 1, n))
        )

    def reach(level, spent):
        best = level
        for t, test in numbered:
            if t in spent or level >= 3 or not counts(t, level + 1):
                continue
            if level == 0:
                best = max(best, reach(1, spent | {t}))
                continue
            for w, work in numbered[:t]:
                if w in spent or work[0] not in ("exercise", "assignment"):
                    continue
                if level == 1:
                    if (work[0] == "exercise" or (work[3] or 2) >= 2) and work[2] <= test[2]:
                        best = max(best, reach(2, spent | {t, w}))
                elif (work[0] == "assignment" and (work[3] or 2) >= 3
                        and not work[1] and work[2] < test[2]):
                    best = max(best, reach(3, spent | {t, w}))
        return best

    return reach(0, frozenset())


def mixed_types(sessions):
    types = [
        (kind, assisted, session, level)
        for kind in ("recall", "exercise", "assignment", "defence")
        for assisted in (False, True)
        for session in sessions
        for level in ((None, 2, 3, 4) if kind == "assignment" else (None,))
    ]
    return types + [
        ("test", False, session, level)
        for session in sessions
        for level in (None, 1, 2, 3)
    ]


def test_promote_reaches_exactly_what_some_allocation_reaches():
    types = mixed_types((1, 2))
    cases = [c for size in range(4) for c in itertools.product(types, repeat=size)]
    # Longer histories leave more ways to spend the wrong record.
    chance = random.Random(0)
    wider = mixed_types((1, 2, 3))
    for _ in range(30000):
        case = [chance.choice(wider) for _ in range(chance.randint(4, 9))]
        cases.append(sorted(case, key=lambda r: r[2]))  # as sessions really run
    empty = new_state(sessions=3)
    reached = set()
    for records in cases:
        state = dict(
            empty,
            concepts={"caching": dict(concept(empty))},
            evidence=[],
        )
        for kind, assisted, session, level in records:
            if kind == "test":
                exam(state, level or 3, session, result="pass" if level else "fail")
                continue
            add(state, kind, session, assisted=assisted)
            if level:
                state["evidence"][-1]["level"] = level
            else:  # a record saved before levels were recorded
                state["evidence"][-1].pop("level", None)
        while not rules.promotion_gap(state, "caching"):
            promote(state)
        assert concept(state)["level"] == best_level(records), records
        reached.add(concept(state)["level"])
        for e in state["evidence"]:  # no promotion used a level set too low
            if e["kind"] in ("assignment", "test") and e["used_for_level"]:
                assert e.get("level", 2) >= e["used_for_level"]
    assert reached == {0, 1, 2, 3}
