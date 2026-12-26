"""The rules for a lesson must keep naming the parts it has."""
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[2] / "skills/tutor/references"


def rules(name):
    return (REFERENCES / name).read_text(encoding="utf-8")


def test_the_checker_reports_gaps_within_its_limits():
    text = rules("fact-check.md")
    wanted = ("Covers:", "Gaps:", "at most three", "3 pages, 2 searches")
    assert not [words for words in wanted if words not in text]
    assert "6 pages, 6 searches" not in text
