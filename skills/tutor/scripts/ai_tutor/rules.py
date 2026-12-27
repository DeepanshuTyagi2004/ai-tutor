"""Concepts, evidence and the rules for levels.

Every function takes the loaded state and changes it in place. This module
reads and writes no files: callers check that each `source` exists inside the
subject folder before passing it here.
"""
import re
from collections import namedtuple
from datetime import date, timedelta

from .store import ID_RULE, TutorError, check_id, is_id

MAX_LEVEL = 4
MAX_PLACEMENT = 2
DEFAULT_TARGET = 3
BRIEF_LEVELS = (2, 3, 4)  # levels an assignment brief can be set at
TEST_LEVELS = (1, 2, 3, 4)
UNSTATED_BRIEF_LEVEL = 2  # for assignments recorded without a level
# Named in the output when needed. The condition keeps an agent from reading the
# file again only to learn that the capstone was already offered.
CAPSTONE_RULES = (
    "references/capstone.md, unless ## Capstone in roadmap.md has an Offered or "
    "Declined line and no Waiting line"
)
INTERVALS = (2, 7, 21, 60)  # days until the next review, by review step

KINDS = ("recall", "exercise", "assignment", "defence", "test")  # not "diagnostic"
PRACTICE = ("exercise", "assignment")
RESULTS = ("pass", "partial", "fail")


# --- concepts -------------------------------------------------------------


def _concept(state: dict, id: str) -> dict:
    check_id(id, "a concept id")
    try:
        return state["concepts"][id]
    except KeyError:
        raise TutorError("There is no concept %r." % id)


def _check_target(target: int) -> None:
    if target not in range(1, MAX_LEVEL + 1):
        raise TutorError("The target level must be 1 to %d." % MAX_LEVEL)


def add_concept(state, id, name, specialist, requires=(), target=DEFAULT_TARGET):
    """Add a concept at level 0. Its prerequisites must already exist."""
    check_id(id, "a concept id")
    if id in state["concepts"]:
        raise TutorError("The concept %r already exists." % id)
    if not name.strip() or not specialist.strip():
        raise TutorError("A concept needs a name and a specialist.")
    check_id(specialist, "an area name")
    _check_target(target)
    requires = list(dict.fromkeys(requires))
    if id in requires:
        raise TutorError("The concept %r cannot require itself." % id)
    # A new concept that only requires existing ones cannot close a longer loop.
    for required in requires:
        _concept(state, required)
    state["concepts"][id] = {
        "name": name,
        "specialist": specialist,
        "requires": requires,
        "level": 0,
        "target": target,
        "level_session": None,
        "review_step": 0,
        "due": None,
        "misconceptions": [],
    }


def set_target(state, id, target):
    concept = _concept(state, id)
    _check_target(target)
    concept["target"] = target


# --- evidence -------------------------------------------------------------


def check_session(state: dict, session: str) -> None:
    if session not in state["sessions"]:
        raise TutorError(
            "There is no session %r. Start one with `session new`." % session
        )


def _check_latest_session(state: dict, session: str, action: str) -> None:
    """level_session and evidence sessions decide what is new enough for a
    level, so nothing is recorded or changed in an older session.
    """
    check_session(state, session)
    if session != state["sessions"][-1]:
        raise TutorError(
            "%s in the latest session, %s, not %s."
            % (action, state["sessions"][-1], session)
        )


def _record(state, id, kind, result, source, session, today, assisted, variant) -> dict:
    number = max((int(e["id"][1:]) for e in state["evidence"]), default=0) + 1
    record = {
        "id": "e%d" % number,
        "concept": id,
        "kind": kind,
        "result": result,
        "assisted": bool(assisted),
        "variant": bool(variant),
        "due_review": False,
        "used_for_level": None,
        "source": source,
        "date": today.isoformat(),
        "session": session,
    }
    state["evidence"].append(record)  # the list stays in the order of recording
    return record


def _is_brief_level(value) -> bool:
    return type(value) is int and value in BRIEF_LEVELS


def _brief_level(record: dict) -> int:
    """The highest level an assignment can count for. A bad value counts for none."""
    level = record.get("level", UNSTATED_BRIEF_LEVEL)
    return level if _is_brief_level(level) else 0


def _is_test_level(value) -> bool:
    return type(value) is int and value in TEST_LEVELS


def _test_level(record: dict) -> int:
    """The highest level a test can count for. A bad value counts for none."""
    level = record.get("level")
    return level if _is_test_level(level) else 0


def _check_level(state, id, kind, source, level) -> None:
    if kind == "assignment":
        if not _is_brief_level(level):
            raise TutorError(
                "An assignment needs the level its brief was set at: give "
                "--level 2, 3 or 4."
            )
    elif kind == "test":
        if not _is_test_level(level):
            raise TutorError("A test needs the level it tested: give --level 1, 2, 3 or 4.")
        for e in state["evidence"]:  # a correction stays the same test
            same = (e["concept"], e["kind"], e["source"]) == (id, kind, source)
            if same and e.get("level") != level:
                raise TutorError(
                    "%s records a level %s test of %r from %s. A corrected result "
                    "keeps that level; a new test needs a new source file."
                    % (e["id"], e.get("level"), id, source)
                )
    elif level is not None:
        raise TutorError(
            "--level is only for an assignment or a test, not for %s." % kind
        )


def add_evidence(
    state, id, kind, result, source, session, today, assisted=False, variant=False,
    level=None,
) -> str:
    """Record one result and return its id. It does not change the level."""
    _concept(state, id)
    if kind not in KINDS:
        raise TutorError("The kind must be one of: %s." % ", ".join(KINDS))
    if result not in RESULTS:
        raise TutorError("The result must be one of: %s." % ", ".join(RESULTS))
    if kind == "test" and assisted:
        raise TutorError(
            "A test is never assisted. A test where help was given is stopped, "
            "not recorded."
        )
    _check_level(state, id, kind, source, level)
    _check_latest_session(state, session, "Record evidence")
    if result == "pass":
        for e in state["evidence"]:
            if (e["concept"], e["kind"], e["source"], e["result"]) == (
                id, kind, source, "pass"
            ):
                raise TutorError(
                    "%s already records a passed %s for %r from %s. One piece of "
                    "work counts once. Save new work as a new source file."
                    % (e["id"], kind, id, source)
                )
    record = _record(
        state, id, kind, result, source, session, today, assisted, variant
    )
    if level is not None:
        record["level"] = level
    return record["id"]


# --- levels ---------------------------------------------------------------


def _start_reviews(concept: dict, today: date) -> None:
    concept["review_step"] = 0
    concept["due"] = (today + timedelta(days=INTERVALS[0])).isoformat()


def place(state, id, level, source, session, today):
    """Set the starting level from a diagnostic, once, before other evidence."""
    concept = _concept(state, id)
    if level not in range(MAX_PLACEMENT + 1):
        raise TutorError(
            "Placement can only set level 0 to %d. Higher levels need practice, "
            "a passed test and `promote`." % MAX_PLACEMENT
        )
    # The placement session becomes level_session, as in promote().
    _check_latest_session(state, session, "Place")
    if any(e["concept"] == id for e in state["evidence"]):
        raise TutorError(
            "%r already has evidence, so it cannot be placed. Use `promote`." % id
        )
    record = _record(
        state, id, "diagnostic", "pass", source, session, today, False, False
    )
    record["used_for_level"] = level or None
    concept["level"] = level
    concept["level_session"] = session
    if level:
        _start_reviews(concept, today)


# A record with when its work was done: the positions in the evidence list and
# in the session list of the first record of the same work. A later correction
# of a result therefore counts from the first judgment, not from the dispute.
_Done = namedtuple("_Done", "at session record")


def _history(state: dict, id: str) -> list:
    """Every record of this concept, in the order of recording."""
    order = {session: n for n, session in enumerate(state["sessions"])}
    first, found = {}, []
    for position, e in enumerate(state["evidence"]):
        if e["concept"] != id:
            continue
        # A due review is a new answer even if its source was used before.
        work = position if e.get("due_review") else (e["kind"], e["source"])
        at, session = first.setdefault(work, (position, order.get(e["session"], -1)))
        found.append(_Done(at, session, e))
    return found


def _usable(history: list) -> list:
    """Passed records that can still support a level.

    A failed due review cancels all work done before it.
    """
    cancelled = max(
        (
            d.at
            for d in history
            if d.record.get("due_review") and d.record["result"] == "fail"
        ),
        default=-1,
    )
    return [
        d
        for d in history
        if d.at > cancelled
        and d.record["result"] == "pass"
        and d.record["used_for_level"] is None
    ]


def _solo(done: list, kind: str) -> list:
    return [
        d for d in done if d.record["kind"] == kind and not d.record["assisted"]
    ]


def _practice(state: dict, concept: dict, usable: list, level: int) -> list:
    """The practice that lets a test for `level` count, best to spend first."""
    if level == 2:
        found = [
            d
            for d in usable
            if d.record["kind"] == "exercise"
            or d.record["kind"] == "assignment" and _brief_level(d.record) >= 2
        ]
        # Those that can serve level 3 last, and among equals the lowest brief.
        useful = _work_for(found, 3)
        return [d for d in found if d not in useful] + useful
    work = _solo(usable, "assignment")
    if level == 4:  # sessions are ordered by position, never by their text
        order = {session: n for n, session in enumerate(state["sessions"])}
        reached = order.get(concept["level_session"], len(order))
        work = [d for d in work if d.record["variant"] and d.session > reached]
    return _work_for(work, level)


def _work_for(done: list, level: int) -> list:
    """Unassisted assignments set high enough for `level`, lowest brief first."""
    return sorted(
        (
            d
            for d in _solo(done, "assignment")
            if _brief_level(d.record) >= level
        ),
        key=lambda d: _brief_level(d.record),
    )


def _failed_tests(history: list) -> list:
    """Tests with no passing result, oldest first."""
    tests = [d for d in history if d.record["kind"] == "test"]
    passed = {d.at for d in tests if d.record["result"] == "pass"}
    return [d for d in tests if d.at not in passed]


def _practised_since(history: list, failed, before: float) -> bool:
    """True if practice was passed after the failed test and before `before`."""
    return any(
        d.record["kind"] in PRACTICE
        and d.record["result"] == "pass"
        and failed.at < d.at < before
        for d in history
    )


def _against(history: list, test, level: int, practice: list):
    """(the practice that may be spent with it, None) if this passed test counts
    for `level`, else (None, why it does not)."""
    failed = [d for d in _failed_tests(history) if d.at < test.at]
    if failed:
        last = failed[-1]
        if test.session <= last.session:
            return None, "a retake needs a later session than the failed test %s" % (
                last.record["id"]
            )
        if _test_level(test.record) > 1 and not _practised_since(
            history, last, test.at
        ):
            return None, (
                "a retake needs a new passed exercise or assignment between it "
                "and the failed test %s" % last.record["id"]
            )
    if level == 1:
        return [None], None
    before = [d for d in practice if d.at < test.at]
    if not before:
        return None, "it was recorded before the practice"
    # Level 2 may be tested in the session of its practice; higher ones may not.
    works = [
        d
        for d in before
        if d.session < test.session or level == 2 and d.session == test.session
    ]
    if not works:
        return None, "it needs a later session than the assignment"
    return works, None


def _options(state, concept, history, usable, level):
    """(each way to reach `level`, the preferred first; why a test does not
    count). A way is the records it would spend."""
    practice = [] if level == 1 else _practice(state, concept, usable, level)
    # Lowest sufficient level first, so that a higher test is kept.
    tests = sorted(
        (d for d in _solo(usable, "test") if _test_level(d.record) >= level),
        key=lambda d: _test_level(d.record),
    )
    ways, rejected = [], []
    for test in tests:
        works, why = _against(history, test, level, practice)
        if why is None:
            ways.extend([test] if work is None else [work, test] for work in works)
        else:
            rejected.append(
                "%s does not count for level %d: %s"
                % (test.record["id"], level, why)
            )
    return ways, rejected


def _reach(state, concept, history, usable, level) -> int:
    """The highest level these records reach, going on from `level`, up to 3.
    Level 4 needs work from after level 3, so nothing saved now counts for it."""
    best = level
    if level < 3:
        for way in _options(state, concept, history, usable, level + 1)[0]:
            left = [d for d in usable if d not in way]
            best = max(best, _reach(state, concept, history, left, level + 1))
            if best == 3:
                break
    return best


def _set_too_low(done: list, level: int) -> str:
    """A note on assignments that would count, had their brief been set higher."""
    low = [
        "%s (set at level %d)" % (d.record["id"], _brief_level(d.record))
        for d in done
        if 0 < _brief_level(d.record) < level
    ]
    if not low:
        return ""
    return " (needs a brief at level %d or higher; set lower: %s)" % (
        level, ", ".join(low)
    )


def _no_practice(state, concept, usable: list, level: int) -> str:
    """What practice a test for `level` needs."""
    work = _solo(usable, "assignment")
    if level == 2:
        return "practice first: one passed exercise or assignment, help allowed"
    if level == 3:
        return "practice first: one unassisted assignment pass%s" % (
            _set_too_low(work, 3) or " at level 3 or higher"
        )
    reached = concept["level_session"]
    order = {session: n for n, session in enumerate(state["sessions"])}
    variants = [
        d
        for d in work
        if d.record["variant"] and d.session > order.get(reached, len(order))
    ]
    return (
        "practice first: one unassisted pass on a variant assignment at level 4, "
        "from a session after %s, when level 3 was reached%s"
        % (reached, _set_too_low(variants, 4))
    )


def _timing(state: dict, boundary: int) -> str:
    """A note when the latest session is too early for the next test."""
    if boundary < 0 or boundary < len(state["sessions"]) - 1:
        return ""
    return ", from the next session on (a later session than %s)" % (
        state["sessions"][boundary]
    )


def _select(state: dict, id: str):
    """What the next level needs: (records that would be used, what is missing,
    whether only the test is missing and may be taken now or next session,
    whether that test must wait for the next session).

    Promotion is allowed only when nothing is missing.
    """
    concept = _concept(state, id)
    level = concept["level"] + 1
    if concept["level"] >= concept["target"]:
        advice = (
            "this is the highest level"
            if concept["level"] >= MAX_LEVEL
            else "raise the target first to go higher"
        )
        return [], [
            "a higher target: %r is at level %d with a target of %d, so %s"
            % (id, concept["level"], concept["target"], advice)
        ], False, False

    history = _history(state, id)
    usable = _usable(history)
    ways, rejected = _options(state, concept, history, usable, level)
    if ways:
        # The preferred way, unless it would leave the next level out of reach.
        way = max(
            ways,
            key=lambda way: _reach(
                state, concept, history, [d for d in usable if d not in way], level
            ),
        )
        return [d.record for d in way], [], False, False
    practice = [] if level == 1 else _practice(state, concept, usable, level)

    name = "a passed level %d test" % level
    if level == 1:
        name += " (recall questions)"
    failed = _failed_tests(history)
    boundary, missing = -1, []
    if level > 1 and not practice:
        missing.append(_no_practice(state, concept, usable, level))
    if failed:
        boundary = failed[-1].session
        if level > 1 and not _practised_since(history, failed[-1], float("inf")):
            missing.append(
                "practice before a retake: one new passed exercise or assignment, "
                "help allowed, since the failed test %s" % failed[-1].record["id"]
            )
    if level > 2 and practice:
        boundary = max(boundary, min(d.session for d in practice))
    ready = not missing
    timing = _timing(state, boundary)
    missing.append(name + timing)
    # A rejected test is worth explaining only for the latest one.
    if rejected:
        missing.append(rejected[-1])
    return [], missing, ready, ready and bool(timing)


def promotion_gap(state, id) -> list:
    """What is missing for the next level. Empty when promotion is allowed."""
    return _select(state, id)[1]


def test_ready(state, id) -> bool:
    """True if only the level test is missing and it may be taken now or in the
    next session."""
    return _select(state, id)[2]


def test_wait(state, id) -> bool:
    """True if the level test is ready but not before the next session."""
    return _select(state, id)[3]


def promote(state, id, session, today) -> int:
    """Raise the concept by one level, or refuse and say what is missing."""
    concept = _concept(state, id)
    _check_latest_session(state, session, "Promote")
    records, missing, _, _ = _select(state, id)
    if missing:
        raise TutorError(
            "%r stays at level %d. Missing:\n- %s"
            % (id, concept["level"], "\n- ".join(missing))
        )
    level = concept["level"] + 1
    for record in records:
        record["used_for_level"] = level
    concept["level"] = level
    concept["level_session"] = session
    if concept["due"] is None:  # later promotions keep the review schedule
        _start_reviews(concept, today)
    return level


# --- reviews --------------------------------------------------------------


def review(state, id, result, source, session, today) -> str:
    """Record the answer to a due review, move the schedule, return the id.

    A review is an unassisted recall. A fail lowers the level by one.
    """
    concept = _concept(state, id)
    if result not in RESULTS:
        raise TutorError("The result must be one of: %s." % ", ".join(RESULTS))
    _check_latest_session(state, session, "Review")
    problems = _concept_problems(id, concept)
    if problems:
        raise TutorError("\n".join(problems))
    if concept["level"] == 0 or concept["due"] is None:
        raise TutorError("%r has no review scheduled." % id)
    if concept["due"] > today.isoformat():
        raise TutorError("The review of %r is not due until %s." % (id, concept["due"]))

    # Not add_evidence(): a review counts even if its source already has a pass.
    record = _record(state, id, "recall", result, source, session, today, False, False)
    record["due_review"] = True
    if result == "fail":
        concept["level"] -= 1
        concept["level_session"] = session
        concept["review_step"] = 0
    elif result == "pass":
        concept["review_step"] = min(concept["review_step"] + 1, len(INTERVALS) - 1)
    if concept["level"]:
        days = INTERVALS[concept["review_step"]]
        concept["due"] = (today + timedelta(days=days)).isoformat()
    else:
        concept["due"] = None
    return record["id"]


# --- misconceptions -------------------------------------------------------


def _misconceptions(state: dict, id: str, text: str):
    found = _concept(state, id).get("misconceptions")
    if not isinstance(found, list):
        raise TutorError("The misconceptions of %r are not a list." % id)
    if not text.strip():
        raise TutorError("A misconception needs some text.")
    return found, text.strip()


def add_misconception(state, id, text):
    found, text = _misconceptions(state, id, text)
    if text not in found:
        found.append(text)


def resolve_misconception(state, id, text):
    found, text = _misconceptions(state, id, text)
    if text not in found:
        raise TutorError("%r has no misconception %r." % (id, text))
    found.remove(text)


# --- the capstone ---------------------------------------------------------
# One optional task over several concepts. It changes no level and no evidence,
# and the state has no `capstone` key until one is set.


def _sound_capstone(state: dict) -> None:
    """Refuse to change a damaged capstone, so that nothing in it is lost."""
    if "capstone" in state and _capstone_damage(state):
        raise TutorError(
            "The capstone in state.json is damaged: run `validate` to find the "
            "problem."
        )


def set_capstone(state, name, concepts, session) -> None:
    """Set the capstone, or replace one that has no attempt yet."""
    _sound_capstone(state)
    if not name.strip():
        raise TutorError("A capstone needs a name.")
    if len(concepts) < 2 or len(set(concepts)) != len(concepts):
        raise TutorError("A capstone needs two or more different concepts.")
    for id in concepts:
        _concept(state, id)
    _check_latest_session(state, session, "Set a capstone")
    if state.get("capstone", {}).get("attempts"):
        raise TutorError(
            "The capstone already has an attempt, so it cannot be replaced."
        )
    state["capstone"] = {
        "name": name,
        "concepts": list(concepts),
        "set": session,
        "attempts": [],
    }


def record_capstone(
    state, integration, defence, source, session, today, assisted=False,
    same=str.__eq__,
) -> dict:
    """Record one attempt and return it. It passes when both results pass and no
    help was given. `same` says whether two sources are one file."""
    for result in (integration, defence):
        if result not in RESULTS:
            raise TutorError("A result must be one of: %s." % ", ".join(RESULTS))
    _check_latest_session(state, session, "Record a capstone attempt")
    if "capstone" not in state:
        raise TutorError("There is no capstone. Set one with `capstone set`.")
    _sound_capstone(state)
    found = capstone_status(state)
    # This also keeps a source from passing twice: nothing follows a pass.
    if found["passed"]:
        passed = next(a for a in state["capstone"]["attempts"] if a["passed"])
        raise TutorError(
            "The capstone already passed, from %s. It takes no new attempt."
            % passed["source"]
        )
    for earlier in state["capstone"]["attempts"]:
        if earlier["assisted"] != bool(assisted) and same(earlier["source"], source):
            if earlier["assisted"]:
                raise TutorError(
                    "%s is already recorded with --assisted, and a source keeps "
                    "that. Run this again with --assisted, or save new work to a "
                    "new review file." % source
                )
            raise TutorError(
                "%s is already recorded without --assisted, and a source keeps "
                "that. Only new work in a new review file can be recorded." % source
            )
    if found["missing"]:
        raise TutorError(
            "The capstone is not ready. Bring these concepts to their target "
            "first: %s." % ", ".join(repr(id) for id in found["missing"])
        )
    attempt = {
        "integration": integration,
        "defence": defence,
        "assisted": bool(assisted),
        "passed": _passes(integration, defence, assisted),
        "source": source,
        "date": today.isoformat(),
        "session": session,
    }
    state["capstone"]["attempts"].append(attempt)
    return attempt


def _passes(integration, defence, assisted) -> bool:
    return integration == defence == "pass" and not assisted


def capstone_status(state) -> "dict | None":
    """What the capstone still needs. None when there is none or it is damaged."""
    if "capstone" not in state or _capstone_damage(state):
        return None
    capstone, concepts = state["capstone"], _sound(state)["concepts"]
    missing = [
        id
        for id in capstone["concepts"]
        if id not in concepts or concepts[id]["level"] < concepts[id]["target"]
    ]
    return {
        "name": capstone["name"],
        "concepts": capstone["concepts"],
        "ready": not missing,
        "passed": any(a["passed"] for a in capstone["attempts"]),
        "missing": missing,
        "attempts": len(capstone["attempts"]),
    }


def capstone_offer(state) -> "dict | None":
    """capstone_status, naming the rules to read when it can be worked on."""
    found = capstone_status(state)
    if found and found["ready"] and not found["passed"]:
        found["read"] = CAPSTONE_RULES
    return found


# --- validation and status ------------------------------------------------
# state.json can be edited by hand, so nothing here assumes a value's type.


def _is_date(value) -> bool:
    # The pattern keeps Python 3.9 and 3.11 in step: 3.11 also reads 20261226.
    if not isinstance(value, str) or not re.match(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _is_session(value) -> bool:
    if not isinstance(value, str):
        return False
    day, _, number = value.rpartition("-")
    return _is_date(day) and bool(re.match(r"[1-9][0-9]*\Z", number))


def _is_text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_texts(value) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _is_int(value, low, high) -> bool:
    return type(value) is int and low <= value <= high


def _bad_fields(owner: str, record, checks: dict) -> list:
    """One problem for each field that is missing or has an unusable value."""
    if not isinstance(record, dict):
        return ["%s is not an object." % owner]
    problems = []
    for field, good in checks.items():
        if field not in record:
            problems.append("%s has no %s." % (owner, field))
        elif not good(record[field]):
            problems.append("%s has a bad %s: %r." % (owner, field, record[field]))
    return problems


_CONCEPT_FIELDS = {
    "name": _is_text,
    "specialist": is_id,
    "requires": lambda v: _is_texts(v) and all(map(is_id, v)),
    "level": lambda v: _is_int(v, 0, MAX_LEVEL),
    "target": lambda v: _is_int(v, 1, MAX_LEVEL),
    "level_session": lambda v: v is None or _is_session(v),
    "review_step": lambda v: _is_int(v, 0, len(INTERVALS) - 1),
    "due": lambda v: v is None or _is_date(v),
    "misconceptions": _is_texts,
}

_EVIDENCE_FIELDS = {
    "id": lambda v: isinstance(v, str) and bool(re.match(r"e[0-9]+\Z", v)),
    "concept": _is_text,
    "kind": lambda v: v in KINDS + ("diagnostic",),
    "result": lambda v: v in RESULTS,
    "assisted": lambda v: type(v) is bool,
    "variant": lambda v: type(v) is bool,
    "due_review": lambda v: type(v) is bool,
    "used_for_level": lambda v: v is None or _is_int(v, 1, MAX_LEVEL),
    "source": _is_text,
    "date": _is_date,
    "session": _is_session,
}


def _level_problems(owner: str, record: dict) -> list:
    """`level` belongs to assignments and tests, and caps what each is used for."""
    kind, used = record["kind"], record["used_for_level"]
    if kind == "assignment":
        if "level" in record and not _is_brief_level(record["level"]):
            return ["%s has a bad level: %r." % (owner, record["level"])]
        set_at, what = _brief_level(record), "its brief was set at"
    elif kind == "test":
        if "level" not in record:
            return ["%s has no level." % owner]
        if not _is_test_level(record["level"]):
            return ["%s has a bad level: %r." % (owner, record["level"])]
        if record["assisted"]:
            return ["%s is an assisted test, which should not be recorded." % owner]
        set_at, what = record["level"], "it tested"
    else:
        if "level" in record:
            return [
                "%s has a level, which is only for an assignment or a test." % owner
            ]
        return []
    if used is not None and used > set_at:
        return [
            "%s was used for level %d, but %s level %d." % (owner, used, what, set_at)
        ]
    return []


def _concept_problems(id: str, concept) -> list:
    problems = _bad_fields("Concept %r" % id, concept, _CONCEPT_FIELDS)
    if not is_id(id):
        problems.append("Concept id %r must use only %s." % (id, ID_RULE))
    return problems


def evidence_name(position: int, record) -> str:
    """How a problem refers to an evidence record, even a damaged one."""
    if isinstance(record, dict) and isinstance(record.get("id"), str):
        return "Evidence %s" % record["id"]
    return "Evidence number %d" % (position + 1)


def loops(requires: dict) -> list:
    """Each prerequisite loop once, as a path that returns to its start."""
    found, done = [], set()
    for start in requires:
        if start in done:
            continue
        path = [start]  # walked with a stack, so long chains cannot overflow
        pending = [iter(requires[start])]
        while pending:
            following = next(pending[-1], None)
            if following is None:
                pending.pop()
                done.add(path.pop())
            elif following in path:
                found.append(path[path.index(following):] + [following])
            elif following in requires and following not in done:
                path.append(following)
                pending.append(iter(requires[following]))
    return found


_CAPSTONE_FIELDS = {
    "name": _is_text,
    "concepts": lambda v: _is_texts(v) and len(set(v)) == len(v) >= 2,
    "set": _is_session,
    "attempts": lambda v: isinstance(v, list),
}

_ATTEMPT_FIELDS = {
    "integration": lambda v: v in RESULTS,
    "defence": lambda v: v in RESULTS,
    "assisted": lambda v: type(v) is bool,
    "passed": lambda v: type(v) is bool,
    "source": _is_text,
    "date": _is_date,
    "session": _is_session,
}


def _capstone_damage(state: dict) -> list:
    """Problems that stop the capstone from being used."""
    capstone = state["capstone"]
    problems = _bad_fields("The capstone", capstone, _CAPSTONE_FIELDS)
    if problems:
        return problems
    problems = [
        "The capstone names the unknown concept %r." % id
        for id in capstone["concepts"]
        if id not in state["concepts"]
    ]
    for number, attempt in enumerate(capstone["attempts"], 1):
        owner = "Capstone attempt %d" % number
        found = _bad_fields(owner, attempt, _ATTEMPT_FIELDS)
        if not found and attempt["passed"] != _passes(
            attempt["integration"], attempt["defence"], attempt["assisted"]
        ):
            found = ["%s has a passed that does not fit its results." % owner]
        problems.extend(found)
    return problems


def _capstone_problems(state: dict, sessions: set) -> list:
    """The damage, or else any session the capstone names that does not exist."""
    problems = _capstone_damage(state)
    if problems:
        return problems
    capstone = state["capstone"]
    named = [("The capstone", capstone["set"])] + [
        ("Capstone attempt %d" % number, attempt["session"])
        for number, attempt in enumerate(capstone["attempts"], 1)
    ]
    return [
        "%s has the unknown session %s." % (owner, session)
        for owner, session in named
        if session not in sessions
    ]


def validate(state) -> list:
    """Every problem found in the state. Sources are checked by the caller."""
    problems, sessions = [], set()
    for session in state["sessions"]:
        if not _is_session(session):
            problems.append("There is a bad session id: %r." % (session,))
        elif session in sessions:
            problems.append("The session %s is listed twice." % session)
        else:
            sessions.add(session)

    concepts, requires = state["concepts"], {}
    for id, concept in concepts.items():
        found = _concept_problems(id, concept)
        problems.extend(found)
        if isinstance(concept, dict) and _is_texts(concept.get("requires")):
            requires[id] = concept["requires"]
            problems.extend(
                "Concept %r requires the unknown concept %r." % (id, required)
                for required in concept["requires"]
                if required not in concepts
            )
        if found:
            continue
        reached, level = concept["level_session"], concept["level"]
        if reached is not None and reached not in sessions:
            problems.append("Concept %r has the unknown session %s." % (id, reached))
        if level and reached is None:
            problems.append("Concept %r has level %d but no level_session." % (id, level))
        if level and concept["due"] is None:
            problems.append("Concept %r has level %d but no review date." % (id, level))
        if not level and concept["due"] is not None:
            problems.append("Concept %r has level 0 but a review date." % id)
    problems.extend(
        "The prerequisites form a loop: %s." % " -> ".join(loop)
        for loop in loops(requires)
    )

    ids = set()
    for position, record in enumerate(state["evidence"]):
        owner = evidence_name(position, record)
        found = _bad_fields(owner, record, _EVIDENCE_FIELDS)
        problems.extend(found)
        if found:
            continue
        problems.extend(_level_problems(owner, record))
        if record["id"] in ids:
            problems.append("The evidence id %s is used twice." % record["id"])
        ids.add(record["id"])
        if record["concept"] not in concepts:
            problems.append(
                "%s is for the unknown concept %r." % (owner, record["concept"])
            )
        if record["session"] not in sessions:
            problems.append(
                "%s has the unknown session %s." % (owner, record["session"])
            )
    if "capstone" in state:
        problems.extend(_capstone_problems(state, sessions))
    return problems


def _sound(state) -> dict:
    """The state without its damaged entries, which validate() reports."""
    return {
        "sessions": [s for s in state["sessions"] if _is_session(s)],
        "evidence": [
            e for e in state["evidence"] if not _bad_fields("", e, _EVIDENCE_FIELDS)
        ],
        "concepts": {
            id: c
            for id, c in state["concepts"].items()
            if not _concept_problems(id, c)
        },
    }


def _needed_level(concept) -> int:
    """The level at which a concept counts as met. 2 for a missing or damaged one."""
    return 2 if concept is None else min(2, concept["target"])


def _unmet(sound: dict, concept: dict) -> list:
    """The prerequisites of this concept that are not met."""
    concepts = sound["concepts"]
    return [
        id
        for id in concept["requires"]
        if id not in concepts
        or concepts[id]["level"] < _needed_level(concepts[id])
    ]


def status(state, today) -> dict:
    """Levels, due reviews, what can be worked on next, and any problems."""
    warnings = validate(state)
    concepts = state["concepts"]
    # Damaged entries are reported above and left out of the calculations.
    sound = _sound(state)
    with_evidence = {e["concept"] for e in sound["evidence"]}

    listed, available, due = {}, [], []
    for id, concept in concepts.items():
        if id not in sound["concepts"]:
            kept = concept if isinstance(concept, dict) else {}
            listed[id] = dict(kept, promotion_gap=None, test_ready=False)
            continue
        listed[id] = dict(
            concept,
            promotion_gap=promotion_gap(sound, id),
            test_ready=test_ready(sound, id),
        )
        unmet = _unmet(sound, concept)
        started = concept["level"] > 0 or id in with_evidence
        if concept["level"] < concept["target"] and (started or not unmet):
            available.append(id)
        if started and unmet and concept["level"] < concept["target"]:
            warnings.append(
                "%r stays open, but its prerequisites are not met: %s."
                % (id, ", ".join(repr(required) for required in unmet))
            )
        if (
            concept["level"]
            and concept["due"] is not None
            and concept["due"] <= today.isoformat()
        ):
            due.append((concept["due"], id))
    due.sort()
    found = {
        "concepts": listed,
        "due_now": [{"concept": id, "due": day} for day, id in due[:3]],
        "due_total": len(due),
        "available": available,
        "warnings": warnings,
    }
    capstone = capstone_offer(state)
    if capstone is not None:
        found["capstone"] = capstone
    return found


# --- the course home ------------------------------------------------------


def _proof(record: dict) -> dict:
    """What one passed record shows."""
    kind, level = record["kind"], record.get("level")
    if kind == "diagnostic":
        level = record["used_for_level"]
    elif record["due_review"]:
        kind = "review"
    return {
        "kind": kind,
        "level": level,
        "assisted": record["assisted"],
        "date": record["date"],
        "source": record["source"],
    }


def course_progress(state: dict) -> dict:
    """What the course home shows for each sound concept."""
    sound = _sound(state)
    passed = [
        e
        for e in sound["evidence"]
        # A placement at level 0 used nothing and shows nothing.
        if e["result"] == "pass"
        and not (e["kind"] == "diagnostic" and e["used_for_level"] is None)
    ]
    with_evidence = {e["concept"] for e in sound["evidence"]}
    concepts = {}
    for id, concept in sound["concepts"].items():
        # Level 0 is always below the target.
        locked = concept["level"] == 0 and id not in with_evidence
        concepts[id] = {
            "name": concept["name"],
            "level": concept["level"],
            "target": concept["target"],
            "due": concept["due"],
            "test_ready": test_ready(sound, id),
            "test_wait": test_wait(sound, id),
            "needs": [
                {
                    "id": required,
                    "level": _needed_level(sound["concepts"].get(required)),
                }
                for required in (_unmet(sound, concept) if locked else [])
            ],
            "proof": [_proof(e) for e in passed if e["concept"] == id],
        }
    found = {"concepts": concepts}
    capstone = capstone_status(state)
    if capstone is not None:
        found["capstone"] = capstone
    return found
