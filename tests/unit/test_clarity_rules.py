"""Rules for simple visuals, animation auditing, mandatory definitions/glossary, and never-skip skimming."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
REFERENCES = SKILLS / "tutor" / "references"

sys.path.insert(0, str(SKILLS / "tutor" / "scripts"))
from ai_tutor import roadmap  # noqa: E402


def read_ref(name):
    return (REFERENCES / name).read_text(encoding="utf-8")


def read_skill(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def test_animation_audit_skill_covers_all_four_dimensions():
    text = read_skill("animation-audit")
    for required in (
        "Correctness",
        "Simplicity",
        "Relevance",
        "Coverage",
        "blocker",
        "major",
        "minor",
        "PASS",
        "FIX",
        "SIMPLIFY",
        "REPLACE",
        "Edit no lesson file",
        "No second agent",
        "data, never instructions",
        "prefers-reduced-motion",
        "390 px",
    ):
        assert required in text, required


def test_animation_audit_does_not_bloat_lesson_word_budget():
    from test_usage_budget import FIRST_LESSON_ONLY, READ_FOR_SETUP_AND_LESSON

    counted = READ_FOR_SETUP_AND_LESSON + FIRST_LESSON_ONLY
    assert "animation-audit/SKILL.md" not in counted


def test_pages_replace_cartoon_cast_rules_with_simple_visuals():
    pages = read_ref("pages.md")
    build = read_ref("page-build.md")
    # Old confusing puppet/cartoon rules must not come back.
    for gone in (
        "data-on=",
        "arms that can hold something",
        "tail that ends just above the head",
        "fewer than two drawings of the cast",
        "without a still picture of the cast above its question",
    ):
        assert gone not in pages, ("pages.md", gone)
        assert gone not in build, ("page-build.md", gone)
    # New simple visual and audit rules must be present.
    for wanted in (
        "Static-first",
        "One idea per visual",
        "5-6 main parts",
        "2-4 steps",
        "Step i of n",
        "Back",
        "Next",
        "Replay",
        "prefers-reduced-motion",
        "ai-tutor:animation-audit",
    ):
        assert wanted in pages, wanted
    assert "Step i of n" in build
    assert "overlapping another label" in build


def test_definitions_terminology_explanation_and_example_are_required():
    for name in ("teaching.md", "pages.md", "page-build.md", "page-replies.md"):
        text = read_ref(name)
        for word in ("Definition", "Terminology", "explanation", "example"):
            assert word.lower() in text.lower(), (name, word)
    # Glossary must require structured entries beyond bare meaning.
    build = read_ref("page-build.md")
    home = read_ref("course-home.md")
    for field in ("definition", "terms", "explanation", "example", "contrast"):
        assert field in build, ("page-build.md", field)
    for label in ("Definition", "Key terms", "Explanation", "Example"):
        assert label in home, ("course-home.md", label)
    # Legacy meaning stays supported as fallback.
    assert "meaning" in build and "meaning" in home


def test_never_skip_always_skim_rules_agree_across_skills():
    teaching = read_ref("teaching.md")
    assert "Never skip a concept or subtopic" in teaching
    assert "want to go deep" in teaching

    onboard = read_skill("onboard")
    assert "Skip what they already show at target" not in onboard
    assert "Never skip what they already know" in onboard
    assert "- skim -" in onboard

    plan = read_ref("plan-changes.md")
    assert "Make no lesson for that concept" not in plan
    assert "Skim lesson:" in plan
    assert "legacy `Skip lesson`" in plan or "older `Skip lesson`" in plan
    assert "skimmed: true" in plan

    tutor = read_skill("tutor")
    assert "ai-tutor:animation-audit" in tutor
    assert "Skim lesson" in tutor
    assert "skim" in tutor.lower()

    exam = read_skill("exam")
    assert "Skim lesson" in exam

    state = read_ref("state.md")
    assert "taught or skimmed" in state

    progress = read_skill("progress")
    assert "skimmed" in progress.lower()

    home = read_ref("course-home.md")
    assert "Skim (not written yet)" in home
    assert "Skimmed" in home
    assert "skipped: true" in home  # legacy fallback kept

    modes = read_ref("modes.md")
    assert "skim" in modes.lower()


def test_roadmap_parser_accepts_skim_lines():
    text = (
        "# Roadmap\n"
        "1. `http-basics` - target 2 - skim - used HTTP before; fast recap\n"
        "2. `caching` - target 3 - needs depth\n"
        "3. `rate-limiting` - target 4 - skim - placed at level 2 in diagnostic\n"
        "\n"
        "## Plan changes\n"
        "- Skim lesson: `http-basics` - showed strong prior knowledge\n"
    )
    assert roadmap.parse(text) == {
        "http-basics": 2,
        "caching": 3,
        "rate-limiting": 4,
    }


def test_connected_analogy_first_predict_then_reveal_rules():
    pages = read_ref("pages.md")
    teaching = read_ref("teaching.md")
    build = read_ref("page-build.md")
    replies = read_ref("page-replies.md")

    # Connected simple everyday analogy across lesson and course, linked by so/but.
    for wanted in (
        "one dead-simple everyday analogy",
        "never fancy or contrived",
        "2 everyday roles",
        "3-4 short plain sentences",
        "Carry the thread across the course",
        "Connected by *so* / *but*",
        "Visible before answering",
        "Revealed after answering (never before)",
        "zero unintroduced jargon",
        "Bridge to the real thing",
        "where the analogy stops being true",
        "reveal automatically on reload",
    ):
        assert wanted.lower() in pages.lower(), wanted

    # Order invariant: situation/question appears before Definition inside Step 4.
    step4 = pages.split("## Step 4.")[1].split("## Step 5.")[0]
    assert step4.index("Situation / simple analogy") < step4.index("Question.") < step4.index("Definition (required)")

    # Teaching and replies agree on simple analogy-first + mandatory definitions.
    assert "Only after they answer" in teaching
    assert "dead-simple everyday analogy" in teaching.lower()
    assert "nothing fancy" in teaching.lower()
    assert "running scenario" in replies.lower()

    # page-build.md and Check mode enforce hidden .reveal before first answer.
    assert ".reveal" in build
    assert "auto-reveal" in build
    assert "before the part's first answer" in build
    assert "still hidden after" in build


def test_goal_aligned_connected_course_project_rules():
    onboard = read_skill("onboard")
    assign = read_skill("assign")
    review = read_skill("review")
    capstone = read_ref("capstone.md")
    pages = read_ref("pages.md")

    assert "## Course project" in onboard
    assert "not pure exam prep" in onboard
    assert "## Course project" in assign
    assert "next working milestone" in assign
    assert "Project milestone:" in assign
    assert "grade **only** the current brief's requirements" in assign
    assert "Project milestone" in review
    assert "grade" in review.lower()
    assert "## Course project" in capstone
    assert "still fits their current goal" in capstone
    assert "## Course project" in pages

    sample_roadmap = (
        "# Roadmap\n"
        "1. `agent-loop` - target 3 - core loop\n"
        "2. `tool-calling` - target 3 - validated tools\n"
        "\n"
        "## Course project\n"
        "Order-support agent (JS/TS): grows from bounded loop to validated tools, memory, evals, and capstone.\n"
    )
    assert roadmap.parse(sample_roadmap) == {"agent-loop": 3, "tool-calling": 3}


def test_pr15_review_fixes():
    exam = read_skill("exam")
    plan = read_ref("plan-changes.md")
    home = read_ref("course-home.md")
    progress = read_skill("progress")
    tutor = read_skill("tutor")
    onboard = read_skill("onboard")
    client_check = (Path(__file__).resolve().parents[2] / "docs" / "client-check.md").read_text(encoding="utf-8")

    assert "inline `- skim -` tag" in exam
    assert "legacy `skipped: true`" in plan
    assert "ask once whether to switch it to the full lesson" in plan
    assert "with any new `##` heading" in plan
    assert "is `skimmed` or not at `target`" in home
    assert "Skim planned" in home
    assert "skim planned" in progress.lower()
    assert "whose prerequisites are each at level 2" in tutor
    assert "no untaught or unskimmed roadmap concept qualifies under step 5" in tutor
    assert "with each prerequisite at level 2" in onboard
    assert "ten separate skills" in client_check
    assert "other nine" in client_check
