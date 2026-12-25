"""`session new` must not reuse an id that already has notes in sessions/."""
import json

import pytest

from test_promotion import ok, subject  # noqa: F401  (also sets the script path)


def new(folder):
    return ok(folder, "session", "new")["session"]


def note(folder, name):
    (folder / "sessions").mkdir(exist_ok=True)
    (folder / "sessions" / name).write_text("x", encoding="utf-8")


@pytest.mark.parametrize(
    "name", ["2026-12-26-1.md", "2026-12-26-1-caching-recall-1.md", "2026-12-26-1-diagnostic.md"]
)
def test_an_id_with_a_note_is_skipped(subject, name):
    note(subject, name)
    assert new(subject) == "2026-12-26-2"


def test_every_used_id_is_skipped(subject):
    for name in ("2026-12-26-1.md", "2026-12-26-2-x.md"):
        note(subject, name)
    assert new(subject) == "2026-12-26-3"
    assert new(subject) == "2026-12-26-4"


@pytest.mark.parametrize(
    "name",
    ["2026-12-26-10-x.md", "2026-12-25-1.md", "2026-12-26-1.txt", "notes.md"],
)
def test_other_files_do_not_count(subject, name):
    note(subject, name)
    assert new(subject) == "2026-12-26-1"
