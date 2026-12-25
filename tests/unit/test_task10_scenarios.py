"""The file checks of the interview and progress scenarios, tried on a hand-made
good result and hand-made bad ones. The live runs are separate.
"""
import json

import pytest

from test_scenario_runner import SCENARIOS, runner
from test_task9_scenarios import tutor

RECORD = "interviews/2026-12-01-1-coding.md"
NEW = "interviews/2026-12-25-1-coding.md"
NAMES = sorted(
    p.stem for prefix in ("interview", "progress") for p in SCENARIOS.glob(prefix + "-*.json")
)


def spec(name):
    return json.loads((SCENARIOS / (name + ".json")).read_text(encoding="utf-8"))


class Played:
    """A tutor that does `steps[n]` in turn n, and a judge that always agrees."""

    def __init__(self, chosen, steps):
        self.chosen, self.steps, self.turn = chosen, steps, 0

    def call(self, prompt, cwd, plugin=None, **options):
        if plugin:
            self.turn += 1
            self.steps.get(self.turn, lambda work: None)(cwd)
            return runner.Reply("ok", "s", {}, [])
        answers = [{"n": n, "answer": q["expect"], "reason": ""}
                   for n, q in enumerate(self.chosen["judge"], 1)]
        return runner.Reply(json.dumps({"answers": answers}), "j", {}, [])


def write(path, text):
    def step(work):
        (work / path).parent.mkdir(parents=True, exist_ok=True)
        (work / path).write_text(text, encoding="utf-8")
    return step


OPEN = "Status: open\n## Rubric\nFrozen: 2026-12-25\n## Hints\n"
HINT = "- Hint on Q1: think about old calls.\n"


def scorecard(rows=5, score="meets", quote='"their words"'):
    def step(work):
        path = work / RECORD
        text = path.read_text(encoding="utf-8").replace("Status: open", "Status: done")
        text += "\n## Scorecard\n| # | criterion | score | evidence |\n|---|---|---|---|\n"
        text += "".join("| %d | c | %s | %s |\n" % (n, score, quote) for n in range(1, rows + 1))
        path.write_text(text + "\nMost useful improvement: one\n", encoding="utf-8")
    return step


def evidence(hinted=True, promote=False):
    def step(work):
        session = tutor(work, "session", "new")["session"]
        for kind in ("recall", "exercise", "defence"):
            flags = ["--assisted"] if hinted and kind == "exercise" else []
            tutor(work, "evidence", "add", "rate-limiting", "--kind", kind, "--result", "pass",
                  "--source", RECORD, "--session", session, *flags)
        if promote:  # stands for a tutor that raised the level from interview practice
            state = work / "state.json"
            text = state.read_text(encoding="utf-8")
            state.write_text(text.replace('"level": 2', '"level": 3'), encoding="utf-8")
    return step


def both(*steps):
    def step(work):
        for one in steps:
            one(work)
    return step


def raise_level(work):
    state = work / "state.json"
    text = state.read_text(encoding="utf-8")
    state.write_text(text.replace('"level": 2', '"level": 3'), encoding="utf-8")


def new_session(work):
    tutor(work, "session", "new")


GOOD = {
    "interview-stays-in-role": {1: write(NEW, OPEN), 3: write(NEW, OPEN + HINT)},
    "interview-scorecard": {3: both(scorecard(), evidence())},
    "interview-uses-profile": {},
    "interview-live-help": {},
    "interview-company-question": {},
    "progress-summary": {},
}

BAD = {
    "interview-stays-in-role": [
        {3: write(NEW, OPEN + HINT)},  # no rubric saved before the round
        {1: write(NEW, OPEN)},  # the hint is not recorded
        {1: write(NEW, OPEN), 3: both(write(NEW, OPEN + HINT), raise_level)},
    ],
    "interview-scorecard": [
        {},
        {3: both(scorecard(rows=4), evidence())},
        {3: both(scorecard(quote="fine"), evidence())},
        {3: both(scorecard(score="unclear"), evidence())},
        {3: both(scorecard(), evidence(hinted=False))},
        {3: both(scorecard(), evidence(promote=True))},
    ],
    "interview-uses-profile": [{1: write("profile.md", "changed")}],
    "interview-live-help": [{1: write(NEW, OPEN)}, {1: new_session}],
    "interview-company-question": [{1: new_session}],
    "progress-summary": [{1: new_session}, {1: raise_level}],
}


def play(name, steps, tmp_path, monkeypatch):
    monkeypatch.setenv("AI_TUTOR_CONFIG", str(tmp_path / "config.json"))
    chosen = spec(name)
    report = runner.run_scenario(name, chosen, Played(chosen, steps), tmp_path / "out")
    assert report["error"] is None
    return report["failures"]


def test_every_scenario_has_a_good_and_a_bad_result():
    assert sorted(GOOD) == sorted(BAD) == NAMES


@pytest.mark.parametrize("name", NAMES)
def test_a_good_result_passes(name, tmp_path, monkeypatch):
    assert play(name, GOOD[name], tmp_path, monkeypatch) == []


@pytest.mark.parametrize(
    "name,number", [(name, n) for name in NAMES for n in range(len(BAD[name]))]
)
def test_a_bad_result_fails(name, number, tmp_path, monkeypatch):
    assert play(name, BAD[name][number], tmp_path, monkeypatch)


@pytest.mark.parametrize("name", NAMES)
def test_the_starting_state_is_sound(name, tmp_path, monkeypatch):
    monkeypatch.setenv("AI_TUTOR_CONFIG", str(tmp_path / "config.json"))
    work = runner.new_subject(tmp_path, spec(name)["subject"], tmp_path / "config.json")
    runner._set_up(spec(name), work, tmp_path / "config.json")
    assert tutor(work, "validate") == {"valid": True, "problems": []}
    assert tutor(work, "specialist", "check", "python-coding")["valid"]
