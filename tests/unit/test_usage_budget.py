"""Caps on the words an agent reads. Every word costs the learner usage."""
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"

READ_FOR_SETUP_AND_LESSON = (
    "tutor/SKILL.md", "onboard/SKILL.md", "specialist/SKILL.md",
    "tutor/references/modes.md", "tutor/references/state.md",
    "tutor/references/specialist-format.md", "tutor/references/safety.md",
    "tutor/references/grading.md", "tutor/references/teaching.md",
    "tutor/references/pages.md", "tutor/references/page-build.md",
    "tutor/references/fact-check.md",
)
MOST_WORDS = 14236  # version 0.3.5; every word is paid for at every later step


def test_setup_and_a_lesson_read_no_more_than_before():
    words = {
        name: len((SKILLS / name).read_text(encoding="utf-8").split())
        for name in READ_FOR_SETUP_AND_LESSON
    }
    total = sum(words.values())
    assert total <= MOST_WORDS, "%d words, at most %d: %s" % (total, MOST_WORDS, words)


def test_every_skill_is_under_500_lines():
    skills = sorted(SKILLS.glob("*/SKILL.md"))
    assert skills
    long = {
        path.parent.name: count
        for path in skills
        for count in [len(path.read_text(encoding="utf-8").splitlines())]
        if count >= 500
    }
    assert not long, long
