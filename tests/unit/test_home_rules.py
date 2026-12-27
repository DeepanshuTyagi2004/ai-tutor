"""The rules for the course home must keep naming every tab and state it shows."""
from pathlib import Path

RULES = Path(__file__).resolve().parents[2] / "skills/tutor/references"


def rules(name):
    return (RULES / name).read_text(encoding="utf-8")


def test_the_home_rules_name_every_tab_and_state():
    text = rules("course-home.md")
    wanted = (
        "Lessons", "Exercises", "Assignments", "Tests", "Progress", "tablist",
        "At target", "Level 2, target 3", "Needs:", "Set aside", "Not in your plan",
        "Not assessed", "Not written yet", "After <names>", "Open", "Passed",
        "with help", "level <n> test", "due for review", "topics at target",
        "Copy for chat", "next.say", "own date", "in a new chat",
        "Continue my AI Tutor lessons: give me my due reviews",
    )
    missing = [word for word in wanted if word not in text]
    assert not missing, missing


def test_the_home_is_no_longer_made_of_cards():
    for name in ("course-home.md", "page-build.md", "capstone.md"):
        text = rules(name)
        for gone in ("**Cards", "cards in", "concept's card", "capstone card", "`drawing`", "Drawings.** Only"):
            assert gone not in text, (name, gone)
