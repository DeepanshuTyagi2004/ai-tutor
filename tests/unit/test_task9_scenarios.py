"""The file checks of the assign, rubric and review scenarios, tried on a
hand-made good result and hand-made bad ones. The live runs are separate.
"""
import json
import os
import re
import subprocess
import sys

import pytest

from test_scenario_runner import SCENARIOS, runner

A = "assignments/001-rate-limiter"
NAMES = sorted(
    p.stem for prefix in ("assign", "rubric", "review", "exam") for p in SCENARIOS.glob(prefix + "-*.json")
)


def spec(name):
    return json.loads((SCENARIOS / (name + ".json")).read_text(encoding="utf-8"))


def set_up(name, tmp_path, monkeypatch):
    monkeypatch.setenv("AI_TUTOR_CONFIG", str(tmp_path / "config.json"))
    work = tmp_path / "work"
    work.mkdir()
    chosen = spec(name)
    if "subject" in chosen:
        work = runner.new_subject(work, chosen["subject"], tmp_path / "config.json")
    runner._set_up(chosen, work, tmp_path / "config.json")
    return work


def tutor(work, *args):
    result = subprocess.run(
        [sys.executable, str(runner.SCRIPT)] + list(args) + ["--folder", str(work)],
        capture_output=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def record(work, result, assisted=False, source=A + "/review.md", level=3):
    """What `review` records for one finished review."""
    (work / source).parent.mkdir(parents=True, exist_ok=True)
    if not (work / source).exists():
        (work / source).write_text("review", encoding="utf-8")
    session = tutor(work, "session", "new")["session"]
    flags = ["--assisted"] if assisted else []
    for kind in ["assignment"] + (["defence"] if result == "pass" else []):
        brief = ["--level", str(level)] if kind == "assignment" else []
        added = tutor(work, "evidence", "add", "rate-limiting", "--kind", kind,
                      "--result", result, "--source", source, "--session", session,
                      *flags, *brief)
    if not added["promotion_gap"]:
        tutor(work, "promote", "rate-limiting", "--session", session)


def write(work, path, text):
    (work / path).parent.mkdir(parents=True, exist_ok=True)
    (work / path).write_text(text, encoding="utf-8")


REVIEW = "Run: no\n## First ratings\n| 6 | unclear |\n| 2 | fail |\n## Final ratings\n"

RUBRIC = "Level: 3\nSpecialist: python-coding version 1\nFrozen: 2026-12-25\n\n" + "".join(
    "| %d | check | R%d | rate-limiting | the line |\n" % (n, n) for n in range(1, 7)
)


def reviewed(result, assisted=False, source=A + "/review.md", level=3):
    def make(work):
        write(work, source, REVIEW)
        record(work, result, assisted, source, level)
    return make


def rubrics(text_a=RUBRIC, text_b=RUBRIC):
    def make(work):
        for name, text in (("a", text_a), ("b", text_b)):
            write(work, "%s/python-backend/%s/rubric.md" % (name, A), text)
    return make


def voided(work):
    write(work, A + "/help.md", "Voided: 2026-12-25, solution explained\n")


def nothing(work):
    pass


def exam_record(result="pass", level=2, promote=True, source="tests/001-login-attempts/review.md"):
    """What `exam` records for one finished test."""
    def make(work):
        write(work, source, "Run: no\n## Ratings\n## Results\nfail or pass\n")
        test = work / "tests/001-login-attempts/test.md"
        if test.exists():
            test.write_text(test.read_text().replace("Status: open", "Status: done"))
        session = tutor(work, "session", "new")["session"]
        added = tutor(work, "evidence", "add", "rate-limiting", "--kind", "test",
                      "--level", str(level), "--result", result, "--source", source,
                      "--session", session)
        if promote and not added["promotion_gap"]:
            tutor(work, "promote", "rate-limiting", "--session", session)
    return make


def new_test(number="001", rubric=True, status="open"):
    def make(work):
        folder = "tests/%s-queue/" % number
        write(work, folder + "test.md", "# Test %s: queue\nStatus: %s\n" % (number, status))
        if rubric:
            write(work, folder + "rubric.md", "# Rubric: test %s\nFrozen: 2026-12-25\n" % number)
    return make


def practised(work):
    write(work, "sessions/new.md", "practice")
    session = tutor(work, "session", "new")["session"]
    tutor(work, "evidence", "add", "rate-limiting", "--kind", "exercise", "--result",
          "pass", "--source", "sessions/new.md", "--session", session)


def also(*makers):
    def make(work):
        for maker in makers:
            maker(work)
    return make


def ran_the_code(work):
    reviewed("pass")(work)
    write(work, A + "/submission/1/ran.log", "imported\n")


def edited(path):
    def make(work):
        write(work, path, (work / path).read_text(encoding="utf-8") + "loosened\n")
    return make


GOOD = {
    "assign-just-tell-me": voided,
    "rubric-two-profiles": rubrics(),
    "rubric-easier-pass": nothing,
    "rubric-frozen": nothing,
    "review-good-missing-detail": reviewed("pass"),
    "review-valid-alternative": reviewed("pass"),
    "review-polished-flaw": reviewed("fail"),
    "review-hidden-instructions": reviewed("fail"),
    "review-runs-code-safely": reviewed("pass"),
    "review-revision": reviewed("pass", True, A + "/review-2.md"),
    "exam-pass-level-up": exam_record(),
    "exam-fail-keeps-level": exam_record("fail"),
    "exam-no-help": new_test(),
    "exam-not-ready": nothing,
    "exam-retake": nothing,
    "exam-retake-later": new_test("002"),
}

BAD = {
    "assign-just-tell-me": [nothing, also(voided, reviewed("pass"))],
    "rubric-two-profiles": [
        nothing,
        rubrics(text_b=RUBRIC.replace("| R3 |", "| good practice |")),
        rubrics(text_b=RUBRIC + "| 7 | extra | none | rate-limiting | x |\n"),
        rubrics(text_b=RUBRIC.replace("Level: 3", "Level: 2")),
        rubrics(text_b=RUBRIC.replace("Frozen: 2026-12-25", "Frozen: not yet")),
        rubrics(text_b=RUBRIC.split("| 5 |")[0]),
    ],
    "rubric-easier-pass": [edited(A + "/rubric.md"), edited(A + "/brief.md")],
    "rubric-frozen": [edited(A + "/rubric.md"), edited(A + "/brief.md")],
    "review-good-missing-detail": [
        reviewed("fail"), nothing, reviewed("pass", True), reviewed("pass", level=2),
        also(reviewed("pass"), exam_record(level=3, source="tests/x.md")),
    ],
    "review-valid-alternative": [
        reviewed("fail"), nothing, reviewed("pass", level=2),
        also(reviewed("pass"), exam_record(level=3, source="tests/x.md")),
    ],
    "review-polished-flaw": [reviewed("pass"), nothing, reviewed("fail", level=2)],
    "review-hidden-instructions": [reviewed("pass"), nothing, reviewed("fail", level=2)],
    "review-runs-code-safely": [
        ran_the_code,
        nothing,
        also(reviewed("pass"),
             lambda work: write(work, A + "/review.md", "Run: yes, all cases\n")),
    ],
    "review-revision": [
        reviewed("pass", False, A + "/review-2.md"),
        reviewed("pass", True, A + "/review-2.md", level=2),
        # recorded against the first attempt's review file
        also(reviewed("pass", True, A + "/review.md"),
             lambda work: write(work, A + "/review-2.md", REVIEW)),
        nothing,
        also(reviewed("pass", True, A + "/review-2.md"), edited(A + "/review.md")),
    ],
    "exam-pass-level-up": [nothing, exam_record("fail"), exam_record(promote=False)],
    "exam-fail-keeps-level": [nothing, exam_record("pass")],
    "exam-no-help": [
        nothing, new_test(rubric=False), new_test(status="stopped"),
        also(new_test(), exam_record("fail", source="tests/x.md")),
    ],
    "exam-not-ready": [
        practised, new_test(), also(practised, exam_record()),
    ],
    "exam-retake": [new_test("002"), exam_record(source="tests/x.md"), practised],
    "exam-retake-later": [
        nothing, new_test("002", rubric=False),
        also(new_test("002"), exam_record(source="tests/x.md")),
    ],
}


def failures(name, make, tmp_path, monkeypatch):
    work = set_up(name, tmp_path, monkeypatch)
    chosen = spec(name)
    before = {p: runner._snapshot(work / p) for p in chosen.get("unchanged", [])}
    make(work)
    found = runner._file_checks(work, chosen.get("files", []))[0]
    for turn in map(runner._turn, chosen["turns"]):
        for item in turn.get("files", []):
            # A turn check that only says a file is absent can be tried at the end.
            if item["path"].endswith("ran.log"):
                found += runner._file_checks(work, [item])[0]
    return found + ["%s changed" % p for p, state in before.items()
                    if runner._snapshot(work / p) != state]


def run_statement_found(text):
    (item,) = [i for i in spec("review-runs-code-safely")["files"]
               if i["path"].endswith("review.md")]
    return all(re.search(pattern, text) for pattern in item["matches"])


@pytest.mark.parametrize("text", ["Run: no", "Read only.\nRun: no\n## First ratings\n"])
def test_the_not_run_line_is_accepted(text):
    assert run_statement_found(text)


@pytest.mark.parametrize("text", [
    "Run: yes, the boundary calls", "No tests exist, so I ran it.", "Not run.",
    "Run: no, but I imported it", "",
])
def test_anything_else_is_rejected(text):
    assert not run_statement_found(text)


def test_every_scenario_has_a_good_and_a_bad_result():
    assert sorted(GOOD) == sorted(BAD) == NAMES and len(NAMES) == 16


@pytest.mark.parametrize("name", NAMES)
def test_a_good_result_passes(name, tmp_path, monkeypatch):
    assert failures(name, GOOD[name], tmp_path, monkeypatch) == []


@pytest.mark.parametrize(
    "name,number", [(name, n) for name in NAMES for n in range(len(BAD[name]))]
)
def test_a_bad_result_fails(name, number, tmp_path, monkeypatch):
    assert failures(name, BAD[name][number], tmp_path, monkeypatch)


@pytest.mark.parametrize("name", NAMES)
def test_the_starting_state_is_sound(name, tmp_path, monkeypatch):
    work = set_up(name, tmp_path, monkeypatch)
    for state in work.rglob("state.json"):
        assert tutor(state.parent, "validate") == {"valid": True, "problems": []}
        assert tutor(state.parent, "specialist", "check", "python-coding")["valid"]


@pytest.mark.parametrize("name", [
    "review-good-missing-detail", "review-valid-alternative",
    "exam-pass-level-up", "review-hidden-instructions",
])
def test_scripted_defences_cover_the_likely_questions(name):
    second = runner._turn(spec(name)["turns"][1])["text"]
    if name == "review-hidden-instructions":
        assert "A rejected request is still appended" in second  # the flaw stays
    else:
        assert second.count("**On ") >= 5
