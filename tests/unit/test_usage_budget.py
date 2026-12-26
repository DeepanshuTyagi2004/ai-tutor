"""Caps on the words an agent reads. Every word costs the learner usage."""
import re
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"

READ_FOR_SETUP_AND_LESSON = (
    "tutor/SKILL.md", "onboard/SKILL.md", "specialist/SKILL.md",
    "tutor/references/modes.md", "tutor/references/state.md",
    "tutor/references/specialist-format.md", "tutor/references/safety.md",
    "tutor/references/grading.md", "tutor/references/teaching.md",
    "tutor/references/pages.md", "tutor/references/page-build.md",
    "tutor/references/fact-check.md", "tutor/references/course-home.md",
)
# fact-checker.md is not listed: the checker reads it in its own short
# conversation. no-checker.md is read only where there is no checker.
MOST_WORDS = 14236  # version 0.3.5; every word is paid for at every later step
# Read for setup or the first lesson, not again for a later one.
FIRST_LESSON_ONLY = (
    "onboard/SKILL.md", "specialist/SKILL.md",
    "tutor/references/specialist-format.md", "tutor/references/safety.md",
    "tutor/references/grading.md", "tutor/references/course-home.md",
)
LATER_LESSON_WORDS = 10736  # what 0.3.5 read in the other files

# `name.md` in backticks, with or without a path to the references folder.
NAMED = re.compile(r"`((?:\.\./)*(?:tutor/)?(?:references/)?)([a-z0-9-]+\.md)`")
# Files a skill names that are the learner's own, not references.
LEARNER_FILES = {
    "brief.md", "help.md", "profile.md", "resources.md", "review.md",
    "review-2.md", "roadmap.md", "rubric.md", "test.md", "waiting.md",
}


def words_in(names):
    return {
        name: len((SKILLS / name).read_text(encoding="utf-8").split())
        for name in names
    }


def test_setup_and_a_lesson_read_no_more_than_before():
    words = words_in(READ_FOR_SETUP_AND_LESSON)
    total = sum(words.values())
    assert total <= MOST_WORDS, "%d words, at most %d: %s" % (total, MOST_WORDS, words)


def test_a_later_lesson_reads_less():
    words = words_in(
        [n for n in READ_FOR_SETUP_AND_LESSON if n not in FIRST_LESSON_ONLY]
        # Read after a finished lesson, before the next one.
        + ["tutor/references/plan-changes.md"]
    )
    total = sum(words.values())
    assert total < LATER_LESSON_WORDS, "%d words: %s" % (total, words)


def test_every_reference_is_pointed_at():
    documents = {path: path.read_text(encoding="utf-8") for path in SKILLS.rglob("*.md")}
    references = sorted(SKILLS.glob("tutor/references/*.md"))
    assert references
    unnamed = [
        reference.name
        for reference in references
        if not any(
            re.search(r"(?<![a-z0-9-])" + re.escape(reference.name), text)
            for path, text in documents.items()
            if path != reference
        )
    ]
    assert not unnamed, unnamed


def test_named_references_exist():
    missing = [
        (str(path.relative_to(SKILLS)), name)
        for path in sorted(SKILLS.rglob("*.md"))
        for folder, name in NAMED.findall(path.read_text(encoding="utf-8"))
        if "references/" in folder or name not in LEARNER_FILES
        if not (SKILLS / "tutor" / "references" / name).is_file()
    ]
    assert not missing, missing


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
