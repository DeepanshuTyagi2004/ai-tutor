"""The rules for a lesson must keep naming the parts it has."""
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[2] / "skills/tutor/references"


def rules(name):
    return (REFERENCES / name).read_text(encoding="utf-8")


def test_the_checker_reports_gaps_within_its_limits():
    text = rules("fact-check.md") + rules("fact-checker.md")
    wanted = ("Covers:", "Gaps:", "at most three", "3 pages, 2 searches")
    assert not [words for words in wanted if words not in text]
    assert "6 pages, 6 searches" not in text


def test_the_checker_file_stays_small():
    words = len(rules("fact-checker.md").split())
    assert words <= 650, words


def test_lessons_have_the_new_parts():
    text = rules("pages.md")
    wanted = ("**Warm-up.**", "**Teach it back.**", "**Before and after.**")
    assert not [words for words in wanted if words not in text]


def test_the_teach_back_is_copied_and_answered():
    for name in ("page-build.md", "page-replies.md"):
        assert "TEACH-BACK" in rules(name), name
