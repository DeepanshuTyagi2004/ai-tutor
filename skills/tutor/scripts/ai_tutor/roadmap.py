"""Record an approved roadmap: its concepts, targets and placements.

The levels themselves are changed only by the functions in rules.py.
"""
import re
from pathlib import Path

from . import rules, specialist, store
from .store import TutorError

PREREQUISITE_TARGET = 2  # for a concept that is only required by others

_NUMBERED = re.compile(r"\s*[0-9]+[.)](\s|\Z)")
_LINE = re.compile(
    r"\s*[0-9]+[.)]\s+`(?P<id>[^`]*)`"
    r"(?:\s+[-\u2013\u2014](?:\s+(?P<rest>.*?))?)?\s*\Z"
)
_TARGET = re.compile(r"(?:target|level)\s+(?P<target>[1-4])(?=\Z|[\s\-:,\u2013\u2014])", re.I)
# A target written another way where it belongs, such as `(target 2)`. "Level
# up the basics" is a reason, so "level" needs a number.
_MENTION = re.compile(r"[\W_]*(?:target(?![^\W_])|level[\W_]*[0-9])", re.I)


def parse(text: str) -> dict:
    """{concept id: target, or None if the line states none} from the numbered
    list before any `##` heading."""
    targets = {}
    for number, line in enumerate(text.splitlines(), 1):
        if re.match(r" {0,3}##", line):
            break
        if not _NUMBERED.match(line):
            continue
        found = _LINE.match(line)
        rest = (found["rest"] or "") if found else ""
        stated = _TARGET.match(rest)
        misfit = _MENTION.match(rest) and not stated
        if not found or not store.is_id(found["id"]) or misfit:
            raise TutorError(
                "roadmap.md line %d does not fit ``1. `concept-id` - target N - "
                "reason``, with N from 1 to %d: %s" % (number, rules.MAX_LEVEL, line)
            )
        if found["id"] in targets:
            raise TutorError(
                "roadmap.md line %d lists %r twice." % (number, found["id"])
            )
        targets[found["id"]] = int(stated["target"]) if stated else None
    if not targets:
        raise TutorError("roadmap.md has no numbered concepts before a `##` heading.")
    return targets


def specialist_files(folder: Path):
    """(area names, other file names) of the Markdown files in specialists/."""
    areas, others = [], []
    # By name, because Windows sorts paths without regard to case.
    for path in sorted((Path(folder) / "specialists").glob("*.md"), key=lambda p: p.name):
        if store.is_id(path.stem):
            areas.append(path.stem)
        else:
            others.append(path.name)
    return areas, others


def _catalogue(folder: Path, areas: list) -> dict:
    """{concept id: [(area, ids it requires), ...]} from these specialists."""
    found = {}
    for area in areas:
        checked = store.specialist_path(folder, area)
        try:
            text = checked.read_text(encoding="utf-8-sig")
        except UnicodeError:
            raise TutorError("specialists/%s.md is not UTF-8 text." % area)
        problems, concepts = specialist.read(text, area)
        if problems:
            raise TutorError(
                "specialists/%s.md is not valid:\n- %s" % (area, "\n- ".join(problems))
            )
        for id, requires in concepts.items():
            found.setdefault(id, []).append((area, requires))
    return found


def clashes(folder: Path, area: str, ids) -> list:
    """One problem for each of `ids` that another specialist already lists."""
    listed = {}
    for other in specialist_files(folder)[0]:
        if other == area:
            continue
        try:
            path = store.specialist_path(folder, other)
            concepts = specialist.read(path.read_text(encoding="utf-8-sig"), other)[1]
        except (TutorError, OSError, UnicodeError):
            continue  # its own check reports it
        for id in concepts:
            listed.setdefault(id, other)
    return [
        "The concept id %r is already in specialists/%s.md. Keep it only in the "
        "file that had it first: remove or rename it in the other." % (id, listed[id])
        for id in ids
        if id in listed
    ]


def _find(catalogue: dict, id: str, state: dict):
    """(area, ids it requires) of the one specialist that has `id`."""
    matches = catalogue.get(id, [])
    if not matches:
        raise TutorError("No specialist has the concept %r." % id)
    if len(matches) > 1:
        areas = [area for area, _ in matches]
        used = {c.get("specialist") for c in state["concepts"].values()}
        # Keep the file that concepts were already recorded from.
        edit = [area for area in areas if area not in used] or areas[-1:]
        raise TutorError(
            "The concept %r is in more than one specialist: %s. Remove or rename "
            "it in %s."
            % (
                id, ", ".join(areas), "specialists/%s.md" % edit[-1],
            )
        )
    return matches[0]


def add_concepts(state: dict, folder: Path, placed=()):
    """Add the roadmap concepts of `folder`, any others named in `placed`, and
    what they require, prerequisites first. Return (ids added, ids that existed
    already, names of files in specialists/ that were ignored)."""
    folder = Path(folder)
    path = store.check_source(folder, "roadmap.md")
    try:
        targets = parse(path.read_text(encoding="utf-8-sig"))
    except UnicodeError:
        raise TutorError("roadmap.md is not UTF-8 text.")
    areas, ignored = specialist_files(folder)
    catalogue = _catalogue(folder, areas)
    for id in targets:
        # A later area may list an id again; a recorded concept keeps its own.
        kept = state["concepts"].get(id, {}).get("specialist")
        if kept in [area for area, _ in catalogue.get(id, [])]:
            continue
        if kept:
            raise TutorError(
                "The concept %r was recorded from specialists/%s.md, which no longer "
                "lists it. Put it back there." % (id, kept)
            )
        _find(catalogue, id, state)
    added, already = [], []

    def add(id, unstated):
        if id in added or id in already:
            return
        if id in state["concepts"]:
            already.append(id)
            stated = targets.get(id)
            if stated and state["concepts"][id].get("target") != stated:
                rules.set_target(state, id, stated)
            return
        area, requires = _find(catalogue, id, state)
        for required in requires:
            add(required, PREREQUISITE_TARGET)
        name = id.replace("-", " ")
        target = targets.get(id) or (rules.DEFAULT_TARGET if id in targets else unstated)
        rules.add_concept(
            state, id, name[0].upper() + name[1:], area, requires, target
        )
        added.append(id)

    for id in targets:
        add(id, rules.DEFAULT_TARGET)
    for id in placed:  # tested, but left off the roadmap
        if id not in state["concepts"]:
            add(id, rules.DEFAULT_TARGET)
    return added, already, ignored


def parse_placements(items: list) -> dict:
    """{concept id: level} from `concept=level` words."""
    levels = {}
    for item in items:
        id, _, level = item.partition("=")
        if not re.match(r"[0-9]\Z", level):
            raise TutorError(
                "--place takes <concept>=<level>, such as caching=1, not %r." % item
            )
        store.check_id(id, "a concept id")
        if id in levels:
            raise TutorError("--place names %r twice." % id)
        levels[id] = int(level)
    return levels


def place(state: dict, levels: dict, source: str, session: str, today):
    """Place each concept not placed yet. Return (placed, skipped ids)."""
    placed, skipped = [], []
    for id, level in levels.items():
        concept = state["concepts"].get(id)
        if concept is not None and concept.get("level_session") is not None:
            skipped.append(id)
            continue
        rules.place(state, id, level, source, session, today)
        placed.append({"concept": id, "level": level})
    return placed, skipped
