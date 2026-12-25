"""Concepts, evidence and the rules for levels.

Every function takes the loaded state and changes it in place. This module
reads and writes no files: callers check that each `source` exists inside the
subject folder before passing it here.
"""
from datetime import date, timedelta

from .store import TutorError

MAX_LEVEL = 4
MAX_PLACEMENT = 2
DEFAULT_TARGET = 3
INTERVALS = (2, 7, 21, 60)  # days until the next review, by review step

KINDS = ("recall", "exercise", "assignment", "defence")  # "diagnostic" is place()'s
RESULTS = ("pass", "partial", "fail")


# --- concepts -------------------------------------------------------------


def _concept(state: dict, id: str) -> dict:
    try:
        return state["concepts"][id]
    except KeyError:
        raise TutorError("There is no concept %r." % id)


def _check_target(target: int) -> None:
    if target not in range(1, MAX_LEVEL + 1):
        raise TutorError("The target level must be 1 to %d." % MAX_LEVEL)


def add_concept(state, id, name, specialist, requires=(), target=DEFAULT_TARGET):
    """Add a concept at level 0. Its prerequisites must already exist."""
    if not id or id.split() != [id]:
        raise TutorError("A concept id must be one word, such as http-basics.")
    if id in state["concepts"]:
        raise TutorError("The concept %r already exists." % id)
    if not name.strip() or not specialist.strip():
        raise TutorError("A concept needs a name and a specialist.")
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


def _check_session(state: dict, session: str) -> None:
    if session not in state["sessions"]:
        raise TutorError(
            "There is no session %r. Start one with `session new`." % session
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


def add_evidence(
    state, id, kind, result, source, session, today, assisted=False, variant=False
) -> str:
    """Record one result and return its id. It does not change the level."""
    _concept(state, id)
    if kind not in KINDS:
        raise TutorError("The kind must be one of: %s." % ", ".join(KINDS))
    if result not in RESULTS:
        raise TutorError("The result must be one of: %s." % ", ".join(RESULTS))
    _check_session(state, session)
    if result == "pass":
        for e in state["evidence"]:
            if (e["concept"], e["kind"], e["source"], e["result"]) == (
                id, kind, source, "pass"
            ):
                raise TutorError(
                    "%s already records a passed %s for %r from %s. One piece of "
                    "work counts once." % (e["id"], kind, id, source)
                )
    record = _record(
        state, id, kind, result, source, session, today, assisted, variant
    )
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
            "Placement can only set level 0 to %d. Higher levels need evidence "
            "and `promote`." % MAX_PLACEMENT
        )
    _check_session(state, session)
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


def _usable(state: dict, id: str) -> list:
    """Passed records of this concept that have not supported a level yet."""
    return [
        e
        for e in state["evidence"]
        if e["concept"] == id
        and e["result"] == "pass"
        and e["used_for_level"] is None
    ]


def _select(state: dict, id: str):
    """What the next level needs: (records that would be used, what is missing).

    Promotion is allowed only when nothing is missing.
    """
    concept = _concept(state, id)
    level = concept["level"]
    if level >= concept["target"]:
        advice = (
            "this is the highest level"
            if level >= MAX_LEVEL
            else "raise the target first to go higher"
        )
        return [], [
            "a higher target: %r is at level %d with a target of %d, so %s"
            % (id, level, concept["target"], advice)
        ]

    records = _usable(state, id)

    def of(*kinds):
        return [e for e in records if e["kind"] in kinds]

    def solo(found):
        return [e for e in found if not e["assisted"]]

    if level == 0:
        # Spend assisted records first: only unassisted ones count at level 3.
        found = sorted(of("recall"), key=lambda e: not e["assisted"])
        return found[:1], [] if found else ["one passed recall"]

    if level == 1:
        # Spend an unassisted assignment last: level 3 cannot do without one.
        found = sorted(
            of("exercise", "assignment"),
            key=lambda e: e["kind"] == "assignment" and not e["assisted"],
        )
        return found[:1], [] if found else ["one passed exercise or assignment"]

    if level == 2:
        work = solo(of("assignment"))
        talk = solo(of("recall", "defence"))
        missing = []
        if not work:
            missing.append("one unassisted assignment pass")
        if not talk:
            missing.append("one unassisted recall or defence pass")
        if missing:
            return [], missing
        for first in work:
            for second in talk:
                if first["session"] != second["session"]:
                    return [first, second], []
        return [], [
            "an unassisted assignment pass and an unassisted recall or defence "
            "pass from different sessions"
        ]

    # Level 4. Sessions are ordered by their position, never by their text.
    order = {session: n for n, session in enumerate(state["sessions"])}
    reached = order.get(concept["level_session"], len(order))
    later = [e for e in solo(records) if order.get(e["session"], -1) > reached]
    work = [e for e in later if e["kind"] == "assignment" and e["variant"]]
    talk = [e for e in later if e["kind"] == "defence"]
    since = "from a session after %s, when level 3 was reached" % concept["level_session"]
    missing = []
    if not work:
        missing.append("one unassisted pass on a variant assignment " + since)
    if not talk:
        missing.append("one unassisted defence pass " + since)
    return (work[:1] + talk[:1], []) if not missing else ([], missing)


def promotion_gap(state, id) -> list:
    """What is missing for the next level. Empty when promotion is allowed."""
    return _select(state, id)[1]


def promote(state, id, session, today) -> int:
    """Raise the concept by one level, or refuse and say what is missing."""
    concept = _concept(state, id)
    _check_session(state, session)
    # level_session decides which evidence is new enough for level 4, so an
    # older session must not be recorded as the one that reached a level.
    if session != state["sessions"][-1]:
        raise TutorError(
            "Promote in the latest session, %s, not %s."
            % (state["sessions"][-1], session)
        )
    records, missing = _select(state, id)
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
