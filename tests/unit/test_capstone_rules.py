"""The rules for the capstone and for scope must keep naming what they rely on."""
from pathlib import Path

from test_usage_budget import FIRST_LESSON_ONLY, READ_FOR_SETUP_AND_LESSON

SKILLS = Path(__file__).resolve().parents[2] / "skills"


def read(name):
    return (SKILLS / name).read_text(encoding="utf-8")


def test_the_capstone_rules_name_the_commands():
    text = read("tutor/references/capstone.md")
    wanted = ("capstone set", "capstone record", "Capstone: yes")
    assert not [word for word in wanted if word not in text]


def test_the_roadmap_says_its_scope():
    text = read("onboard/SKILL.md")
    assert "Assumed:" in text and "Left out:" in text


def test_new_references_cost_no_lesson():
    counted = READ_FOR_SETUP_AND_LESSON + FIRST_LESSON_ONLY
    for name in ("tutor/references/capstone.md", "tutor/references/scope-check.md"):
        assert (SKILLS / name).is_file()
        assert name not in counted
