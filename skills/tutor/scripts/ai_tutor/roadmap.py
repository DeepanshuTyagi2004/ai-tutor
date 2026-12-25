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
_TARGET = re.compile(r"target\s+(?P<target>[1-4])(?:\s+[-\u2013\u2014](?:\s.*)?)?\Z", re.I)


def parse(text: str) -> dict:
    """{concept id: target} from the numbered list before any `##` heading."""
    targets = {}
    for number, line in enumerate(text.splitlines(), 1):
        if re.match(r" {0,3}##", line):
            break
        if not _NUMBERED.match(line):
            continue
        found = _LINE.match(line)
        rest = (found["rest"] or "") if found else ""
        stated = _TARGET.match(rest)
        misfit = rest.lower().startswith("target") and not stated
        if not found or not store.is_id(found["id"]) or misfit:
            raise TutorError(
                "roadmap.md line %d does not fit ``1. `concept-id` - target N - "
                "reason``, with N from 1 to %d: %s" % (number, rules.MAX_LEVEL, line)
            )
        if found["id"] in targets:
            raise TutorError(
                "roadmap.md line %d lists %r twice." % (number, found["id"])
            )
        targets[found["id"]] = (
            int(stated["target"]) if stated else rules.DEFAULT_TARGET
        )
    if not targets:
        raise TutorError("roadmap.md has no numbered concepts before a `##` heading.")
    return targets


def _catalogue(folder: Path) -> dict:
    """{concept id: [(area, ids it requires), ...]} from every specialist."""
    found = {}
    for path in sorted((folder / "specialists").glob("*.md")):
        area = path.stem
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


def _find(catalogue: dict, id: str):
    """(area, ids it requires) of the one specialist that has `id`."""
    matches = catalogue.get(id, [])
    if not matches:
        raise TutorError("No specialist has the concept %r." % id)
    if len(matches) > 1:
        raise TutorError(
            "The concept %r is in more than one specialist: %s."
            % (id, ", ".join(area for area, _ in matches))
        )
    return matches[0]


def add_concepts(state: dict, folder: Path):
    """Add the roadmap concepts of `folder` and what they require, prerequisites
    first. Return (ids added, ids that existed already)."""
    folder = Path(folder)
    path = store.check_source(folder, "roadmap.md")
    try:
        targets = parse(path.read_text(encoding="utf-8-sig"))
    except UnicodeError:
        raise TutorError("roadmap.md is not UTF-8 text.")
    catalogue = _catalogue(folder)
    for id in targets:
        # A later area may list an id again; a recorded concept keeps its own.
        kept = state["concepts"].get(id, {}).get("specialist")
        if kept not in [area for area, _ in catalogue.get(id, [])]:
            _find(catalogue, id)
    added, already = [], []

    def add(id):
        if id in added or id in already:
            return
        if id in state["concepts"]:
            already.append(id)
            concept = state["concepts"][id]
            if id in targets and concept.get("target") != targets[id]:
                rules.set_target(state, id, targets[id])
            return
        area, requires = _find(catalogue, id)
        for required in requires:
            add(required)
        name = id.replace("-", " ")
        rules.add_concept(
            state, id, name[0].upper() + name[1:], area, requires,
            targets.get(id, PREREQUISITE_TARGET),
        )
        added.append(id)

    for id in targets:
        add(id)
    return added, already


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
