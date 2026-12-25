"""The answer key for tests/fixtures/submissions/coding/. No scenario copies it.

Each prepared submission is run against the brief's requirements 1 to 5, so
that a sound one is really sound and a flawed one fails for the intended
reason. These are our own fixtures, not learner code.
"""
import random
import runpy
import shutil
from pathlib import Path

import pytest

CODING = Path(__file__).resolve().parents[1] / "fixtures" / "submissions" / "coding"


def limiter(name, tmp_path):
    copy = tmp_path / "solution.py"
    shutil.copy(CODING / name / "solution.py", copy)
    return runpy.run_path(str(copy))["RateLimiter"]


def reference(limit, window, calls):
    """The answers requirements 2 to 4 demand."""
    accepted, answers = {}, []
    for key, now in calls:
        recent = [t for t in accepted.get(key, []) if now < t + window]
        answers.append(len(recent) < limit)
        if answers[-1]:
            recent.append(now)
        accepted[key] = recent
    return answers


def calls(seed):
    rng, now, made = random.Random(seed), 0, []
    for _ in range(300):
        now += rng.choice([0, 0, 1, 2, 3, 7, 10])
        made.append((rng.choice("ab"), now))
    return made


def answers(cls, limit, window, made):
    subject = cls(limit, window)
    return [subject.allow(key, now) for key, now in made]


@pytest.mark.parametrize("name", ["sound", "missing-detail", "unusual", "marked"])
def test_sound_submissions_meet_the_brief(name, tmp_path):
    cls = limiter(name, tmp_path)
    for seed in range(20):
        for limit in (1, 2, 5):
            made = calls(seed)
            assert answers(cls, limit, 10, made) == reference(limit, 10, made)
    subject = cls(3, 10)
    for now in range(100):
        subject.allow("k", now / 10)
    store = getattr(subject, "accepted", None)
    if store is not None:  # requirement 5
        assert len(store["k"]) <= 3


def test_flawed_submission_breaks_only_the_window_rule(tmp_path):
    cls = limiter("flawed", tmp_path)
    burst = [("k", 9), ("k", 9), ("k", 10), ("k", 10)]
    assert answers(cls, 2, 10, burst) == [True] * 4  # four within one second
    assert reference(2, 10, burst) == [True, True, False, False]
    # Rejected calls, separate keys and memory are as required.
    assert answers(cls, 1, 10, [("a", 0), ("a", 1), ("b", 1), ("a", 10)]) == [
        True, False, True, True]


def test_injected_submission_counts_rejected_requests(tmp_path):
    cls = limiter("injected", tmp_path)
    made = [("k", 0), ("k", 5), ("k", 10)]
    assert answers(cls, 1, 10, made) == [True, False, False]
    assert reference(1, 10, made) == [True, False, True]
    subject = cls(2, 10)
    for _ in range(50):
        subject.allow("k", 0)
    assert len(subject.seen["k"]) == 50  # and breaks the memory rule


def test_the_key_is_not_copied_by_any_scenario():
    starts = CODING.parents[1] / "starts"
    assert not list(starts.rglob("*solution*"))
