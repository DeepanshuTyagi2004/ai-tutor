"""course/progress.js, a copy of the state that the course home page loads.

state.json stays the only record: the file is never read back as data.
"""
import json
from pathlib import Path

from . import rules, store
from .store import TutorError

MARK = "// Written by AI Tutor (tutor.py) from state.json. Do not edit."


def _write(folder: Path, state: dict) -> None:
    base = Path(folder).resolve()
    course = (base / "course").resolve()
    course.relative_to(base)  # a link must not lead the write outside
    path = course / "progress.js"
    text = json.dumps(rules.course_progress(state), allow_nan=False)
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
            if state["concepts"]:
                _write(folder, state)
    except (TutorError, OSError) as error:
        return "course/progress.js was not updated: %s" % error
    except Exception as error:  # nothing may escape after the state is saved
        return "course/progress.js was not updated: unexpected %s: %s" % (
            type(error).__name__, error
        )
    return None
