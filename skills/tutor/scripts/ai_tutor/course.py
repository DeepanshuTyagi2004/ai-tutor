"""course/progress.js, a copy of the state that the course home page loads.

It also lists the open assignments, from their folders. state.json stays the
only record: the file is never read back as data.
"""
import json
import re
from pathlib import Path

from . import rules, store
from .store import TutorError

MARK = "// Written by AI Tutor (tutor.py) from state.json. Do not edit."

_HEADING = re.compile(r"#\s+(.*)")
_NUMBER = re.compile(r"Assignment\s+[0-9]+\s*:")
_REVIEW = re.compile(r"review(?:-([0-9]+))?\.md")


def _read(base: Path, path: Path) -> str:
    """The text of a file in the subject folder, never of one outside it."""
    path.resolve().relative_to(base)
    return store._retry(path.read_bytes).decode("utf-8-sig", "strict")


def _finished(base: Path, home: Path) -> bool:
    """Whether the latest review is complete and recorded (modes.md)."""
    reviews = [
        (int(found.group(1) or 1), path)
        for path in home.iterdir()
        for found in [_REVIEW.fullmatch(path.name)]
        if found
    ]
    if not reviews:
        return False
    lines = _read(base, max(reviews)[1]).splitlines()
    return any(line.rstrip() == "## Final ratings" for line in lines) and any(
        line.startswith("Recorded:") for line in lines
    )


def _open_assignment(base: Path, home: Path) -> "dict | None":
    """One assignment folder, or None if it is not open or cannot be read."""
    home.resolve().relative_to(base)
    help_file = home / "help.md"
    if help_file.exists() and any(
        line.startswith("Voided:") for line in _read(base, help_file).splitlines()
    ):
        return None
    if _finished(base, home):
        return None
    lines = _read(base, home / "brief.md").splitlines()
    heading = next(filter(None, map(_HEADING.match, lines)), None)
    title = _NUMBER.sub("", heading.group(1), 1).strip() if heading else ""
    if not title:
        return None
    header = {}
    for line in lines:
        if line.startswith("## "):
            break
        name, _, value = line.partition(":")
        header[name] = value.strip()
    level = header.get("Level")
    return {
        "title": title,
        "level": int(level) if level in ("2", "3", "4") else None,
        "capstone": header.get("Capstone", "").lower() == "yes",
        "concepts": [
            word for word in re.split(r"[\s,]+", header.get("Concepts", ""))
            if store.is_id(word)
        ],
        "source": (home / "brief.md").relative_to(base).as_posix(),
    }


def _open_assignments(base: Path) -> list:
    """The assignments with a brief, not voided and not finished."""
    try:
        folder = base / "assignments"
        folder.resolve().relative_to(base)
        homes = sorted(folder.iterdir())
    except (OSError, ValueError, RuntimeError):
        return []
    found = []
    for home in homes:
        try:
            item = _open_assignment(base, home)
        except (OSError, ValueError, RuntimeError):
            continue
        if item:
            found.append(item)
    return found


def home_note(folder: Path) -> "str | None":
    """What to do about a home whose tabs follow earlier rules, else None.

    The agent writes the home, so only its text shows which rules it follows:
    the current ones use `test_wait`. A home without tabs has its own offer in
    course-home.md. Said here, not in a reference, so that only those courses
    pay for reading it.
    """
    base = Path(folder).resolve()
    try:
        text = "".join(
            _read(base, path)
            for path in (base / "course" / "course.js", base / "index.html")
            if path.exists()
        )
    except (OSError, ValueError):
        return None
    if "tablist" not in text or "test_wait" in text:
        return None
    return (
        "The course home was drawn by earlier rules. Once, in this session, after "
        "what the learner asked for: read references/course-home.md, correct the "
        "due strip, `skipped` and `test_wait` in course/course.js, and run the "
        "home's check. Keep the look and everything else."
    )


def _write(folder: Path, state: dict) -> None:
    base = Path(folder).resolve()
    course = (base / "course").resolve()
    course.relative_to(base)  # a link must not lead the write outside
    path = course / "progress.js"
    found = rules.course_progress(state)
    found["assignments"] = _open_assignments(base)
    text = json.dumps(found, allow_nan=False)
    # "<" is escaped so that no name can close a script element.
    text = "%s\nwindow.PROGRESS = %s;\n" % (MARK, text.replace("<", "\\u003c"))
    course.mkdir(exist_ok=True)
    if path.exists():
        old = store._retry(path.read_bytes)
        if old.split(b"\n", 1)[0].rstrip(b"\r") != MARK.encode("ascii"):
            raise TutorError("%s was not written by AI Tutor, so it is kept." % path)
        if old == text.encode("ascii"):
            return
    store.write_text(path, text)


def update(folder: Path) -> "str | None":
    """Bring progress.js up to date. Returns a warning if it could not.

    The caller has already saved the state, so a failure here must not fail it.
    """
    try:
        with store.locked(Path(folder) / store.STATE_FILE):
            state = store.load(folder)
            # An emptied course keeps its home, so its old file is redone.
            if state["concepts"] or (Path(folder) / "course" / "progress.js").exists():
                _write(folder, state)
    except (TutorError, OSError) as error:
        return "course/progress.js was not updated: %s" % error
    except Exception as error:  # nothing may escape after the state is saved
        return "course/progress.js was not updated: unexpected %s: %s" % (
            type(error).__name__, error
        )
    return None
