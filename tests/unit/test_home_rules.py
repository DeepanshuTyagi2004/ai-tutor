"""The rules for the course home must keep naming every state it shows."""
from pathlib import Path

HOME = Path(__file__).resolve().parents[2] / "skills/tutor/references/course-home.md"


def test_the_home_rules_name_every_state():
    text = HOME.read_text(encoding="utf-8")
    wanted = (
        "At target", "Needs:", "Set aside", "Not assessed", "**Locked**", "**Proof.**",
        "next.say", "Continue my AI Tutor lessons: give me my due reviews", "own date", "No lesson yet",
    )
    missing = [word for word in wanted if word not in text]
    assert not missing, missing
