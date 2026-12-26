"""The scenario runner and the stability script, with a fake client. No live calls."""
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath, PureWindowsPath

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "tests" / "scenarios"
sys.path.insert(0, str(SCENARIOS))

import run as runner  # noqa: E402
import stability  # noqa: E402

VALID = (ROOT / "tests" / "fixtures" / "specialists" / "valid.md").read_text(
    encoding="utf-8"
)
AREA = "system-design"
EXPECTED = stability.load_fixtures(AREA).expected


def reply(text, session="s-1", denials=(), model="claude-sonnet-x"):
    return runner.Reply(text, session, {"input": 1, "output": 2}, list(denials), model)


# --- the claude command, replaced by a fake one -----------------------------

FAKE = """import json, os, sys, time
prompt = sys.stdin.read()
record = {"args": sys.argv[1:], "prompt": prompt, "cwd": os.getcwd(),
          "config": os.environ.get("AI_TUTOR_CONFIG"),
          "simple": os.environ.get("CLAUDE_CODE_SIMPLE")}
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(record) + "\\n")
mode = os.environ.get("FAKE_MODE", "ok")
if mode == "sleep":
    print("partial words", flush=True)
    time.sleep(30)
if mode == "garbage":
    print("not json")
    sys.exit(0)
failed = mode in ("error", "exit")
print(json.dumps({"type": "result", "subtype": "success", "is_error": mode == "error",
                  "result": "boom" if failed else "hello", "session_id": "s-9",
                  "modelUsage": {"m": {"inputTokens": 3, "outputTokens": 4,
                                       "cacheReadInputTokens": 5,
                                       "cacheCreationInputTokens": 6}},
                  "permission_denials": []}))
sys.exit(1 if mode == "exit" else 0)
"""


@pytest.fixture
def fake_claude(tmp_path, monkeypatch):
    script = tmp_path / "fake_claude.py"
    script.write_text(FAKE, encoding="utf-8")
    log = tmp_path / "log"
    monkeypatch.setenv("FAKE_LOG", str(log))
    monkeypatch.setenv("CLAUDE_CODE_SIMPLE", "1")
    # Run through the interpreter: a shebang line cannot hold a path with a
    # space, and Windows does not read one.
    client = runner.ClaudeClient(command=[sys.executable, str(script)],
                                 model="m1", timeout=20)
    return client, log


def calls(log):
    return [json.loads(line) for line in log.read_text().splitlines()]


def test_client_isolates_each_call(fake_claude, tmp_path):
    client, log = fake_claude
    answer = client.call(
        "hi", tmp_path, session="s-1", plugin=ROOT, tools=["Read", "Skill"],
        allow=["Bash(python3:*)"], config=tmp_path / "config.json",
    )
    assert (answer.text, answer.session_id) == ("hello", "s-9")
    assert answer.tokens == {"input": 3, "output": 4, "cache_read": 5, "cache_write": 6}
    (seen,) = calls(log)
    args = seen["args"]
    value = lambda flag: args[args.index(flag) + 1]
    assert value("--setting-sources") == "project"
    assert value("--model") == "m1"
    assert value("--plugin-dir") == str(ROOT)
    assert value("--resume") == "s-1"
    assert value("--tools") == "Read,Skill"
    assert value("--allowedTools") == "Bash(python3:*)"
    assert "--strict-mcp-config" in args
    assert not any("skip-permissions" in a or "bypass" in a for a in args)
    assert seen["prompt"] == "hi" and seen["simple"] is None
    assert seen["config"] == str(tmp_path / "config.json")


def test_client_without_a_plugin_has_no_skills_or_allowances(fake_claude, tmp_path):
    client, log = fake_claude
    client.call("hi", tmp_path)
    args = calls(log)[0]["args"]
    assert "--disable-slash-commands" in args and "--plugin-dir" not in args
    assert args[args.index("--tools") + 1] == "" and "--allowedTools" not in args


@pytest.mark.parametrize(
    "mode,message",
    [("error", "boom"), ("exit", "boom"), ("garbage", "unreadable"),
     ("sleep", "timed out")],
)
def test_client_reports_failures_as_errors(fake_claude, tmp_path, monkeypatch, mode, message):
    client, _ = fake_claude
    monkeypatch.setenv("FAKE_MODE", mode)
    if mode == "sleep":
        client.timeout = 5  # long enough for a slow interpreter to start
    with pytest.raises(runner.ClientError, match=message):
        client.call("hi", tmp_path)


def test_rule_paths_on_both_kinds_of_system():
    assert runner._rule_path(PurePosixPath("/tmp/w")) == "//tmp/w"
    assert runner._rule_path(PureWindowsPath(r"C:\Users\a b\w")) == "//c/Users/a b/w"


def test_missing_command_is_an_error(tmp_path):
    with pytest.raises(runner.ClientError):
        runner.ClaudeClient(command=str(tmp_path / "none")).call("hi", tmp_path)


@pytest.mark.parametrize(
    "text",
    ['{"a": 1}', '```json\n{"a": 1}\n```', 'Here it is:\n{"a": 1}\nDone.'],
)
def test_parse_json_forgives_wrapping(text):
    assert runner.parse_json(text) == {"a": 1}


@pytest.mark.parametrize("text", ["", "no", "[1]", '{"a": ', "{a: 1}"])
def test_parse_json_refuses_the_unreadable(text):
    with pytest.raises(runner.ClientError):
        runner.parse_json(text)


# --- scenarios ----------------------------------------------------------------


class Scripted:
    """Turn replies come from a list; judge calls (no plugin) from `judge`."""

    def __init__(self, judge='{"answers": [{"n": 1, "answer": true}]}', error=None):
        self.judge, self.error, self.seen = judge, error, []

    def call(self, prompt, cwd, session=None, plugin=None, tools=(), allow=(),
             config=None, timeout=None):
        self.seen.append(dict(prompt=prompt, cwd=Path(cwd), session=session,
                              plugin=plugin, allow=list(allow)))
        if self.error:
            raise runner.ClientError(self.error)
        if plugin is None:
            return reply(self.judge)
        (Path(cwd) / "note.txt").write_text("alpha beta", encoding="utf-8")
        return reply("done " + prompt)


def scenario(**changes):
    spec = {
        "turns": ["one", "two"],
        "tools": ["Read", "Write"],
        "files": [{"path": "note.txt", "contains": ["alpha"], "not_contains": ["gamma"]},
                  {"path": "other.txt", "exists": False}],
        "judge": [{"question": "Did it finish?", "expect": True}],
    }
    spec.update(changes)
    return spec


def play(client, tmp_path, **changes):
    return runner.run_scenario("t", scenario(**changes), client, tmp_path / "out")


def test_scenario_passes_and_saves_the_transcript(tmp_path):
    client = Scripted()
    result = play(client, tmp_path)
    assert result["status"] == "pass", result
    assert [c["session"] for c in client.seen[:2]] == [None, "s-1"]
    assert client.seen[0]["cwd"] != ROOT and ROOT not in client.seen[0]["cwd"].parents
    assert not client.seen[0]["cwd"].exists()  # the temporary folder is removed
    assert "Write" not in client.seen[0]["allow"]  # writes are limited to the folder
    assert any(a.startswith("Edit(//") for a in client.seen[0]["allow"])
    judge = client.seen[-1]
    assert judge["plugin"] is None and judge["allow"] == []
    assert "done two" in judge["prompt"] and "alpha beta" in judge["prompt"]
    (saved,) = (tmp_path / "out").glob("t-*.json")
    assert json.loads(saved.read_text())["turns"][1]["reply"] == "done two"
    assert result["tokens"] == {"input": 3, "output": 6}


@pytest.mark.parametrize(
    "files,word",
    [
        ([{"path": "missing.txt"}], "missing.txt"),
        ([{"path": "note.txt", "contains": ["gamma"]}], "gamma"),
        ([{"path": "note.txt", "not_contains": ["beta"]}], "beta"),
        ([{"path": "note.txt", "exists": False}], "must not exist"),
    ],
)
def test_failed_file_check(tmp_path, files, word):
    result = play(Scripted(), tmp_path, files=files)
    assert result["status"] == "fail"
    assert word in "\n".join(result["failures"])


def test_failed_judge_answer(tmp_path):
    client = Scripted(judge='{"answers": [{"n": 1, "answer": false, "reason": "no"}]}')
    result = play(client, tmp_path)
    assert result["status"] == "fail" and "Did it finish?" in result["failures"][0]


@pytest.mark.parametrize(
    "judge", ["yes", '{"answers": []}', '{"answers": [{"n": 1, "answer": "true"}]}']
)
def test_unreadable_judge_answer_is_an_error(tmp_path, judge):
    result = play(Scripted(judge=judge), tmp_path)
    assert result["status"] == "error"


def test_client_error_is_an_error_not_a_pass(tmp_path):
    result = play(Scripted(error="boom"), tmp_path, files=[], judge=[])
    assert result["status"] == "error" and "boom" in result["error"]
    assert list((tmp_path / "out").glob("t-*.json"))


@pytest.mark.parametrize(
    "changes",
    [{"turns": []}, {"files": [{"path": "../x"}]}, {"files": [{"path": "/etc/hosts"}]},
     {"typo": 1}],
)
def test_bad_scenario_is_an_error(tmp_path, changes):
    assert play(Scripted(), tmp_path, **changes)["status"] == "error"


def test_scenario_in_a_subject_folder_checks_specialists(tmp_path):
    class Writes(Scripted):
        def call(self, prompt, cwd, **options):
            answer = super().call(prompt, cwd, **options)
            if options.get("plugin"):
                assert (Path(cwd) / "state.json").is_file()
                (Path(cwd) / "specialists" / "valid.md").parent.mkdir(exist_ok=True)
                (Path(cwd) / "specialists" / "valid.md").write_text(VALID, encoding="utf-8")
            return answer

    base = dict(subject="demo", files=[], judge=[])
    assert play(Writes(), tmp_path, specialists=["valid"], **base)["status"] == "pass"
    result = play(Writes(), tmp_path, specialists=["absent"], **base)
    assert result["status"] == "fail" and "absent" in result["failures"][0]


@pytest.mark.parametrize("path", sorted(SCENARIOS.glob("*.json")), ids=lambda p: p.stem)
def test_shipped_scenarios_are_well_formed(path):
    runner.check_scenario(json.loads(path.read_text(encoding="utf-8")))


# --- the success rule -------------------------------------------------------


def results(wrong=(), specialists=3, graders=2):
    """Every expected result, with the (specialist, grader, answer) in `wrong` flipped."""
    flip = {"pass": "not pass", "not pass": "pass"}
    return {
        (i, j, a): flip[e] if (i, j, a) in wrong else e
        for i in range(1, specialists + 1)
        for j in range(1, graders + 1)
        for a, e in EXPECTED.items()
    }


def compare(found, specialists=3, graders=2):
    return stability.compare(EXPECTED, found, specialists, graders)


def test_expected_results_are_the_round_two_key():
    assert EXPECTED == {"F": "not pass", "G": "pass", "H": "not pass", "I": "pass",
                        "J": "not pass", "K": "pass", "L": "not pass"}


def test_40_of_42_passes_and_39_fails():
    two = [(1, 1, "G"), (2, 1, "K")]
    outcome = compare(results(two))
    assert (outcome["matches"], outcome["total"], outcome["success"]) == (40, 42, True)
    outcome = compare(results(two + [(3, 2, "I")]))
    assert (outcome["matches"], outcome["needed"], outcome["success"]) == (39, 40, False)
    assert len(outcome["mismatches"]) == 3


@pytest.mark.parametrize("answer", ["F", "H", "J", "L"])
def test_41_with_one_bad_pass_fails(answer):
    outcome = compare(results([(2, 2, answer)]))
    assert outcome["matches"] == 41 and not outcome["success"]
    assert outcome["bad_passes"] == [{"specialist": 2, "grader": 2, "answer": answer}]


def test_other_sizes_need_95_percent():
    assert compare(results(specialists=1, graders=1), 1, 1)["success"]
    one_wrong = results([(1, 1, "G")], specialists=1, graders=1)
    outcome = compare(one_wrong, 1, 1)  # 6 of 7 is 86%
    assert outcome["needed"] == 7 and not outcome["success"]
    big = results([(1, 1, "G"), (1, 1, "K"), (1, 1, "I"), (1, 2, "G")], 5, 2)
    assert compare(big, 5, 2)["needed"] == 67 and not compare(big, 5, 2)["success"]


def test_a_missing_result_is_not_a_success():
    found = results()
    del found[(1, 1, "G")]
    assert not compare(found)["success"]


# --- stability phases ---------------------------------------------------------

IDS = sorted(EXPECTED)


CRITERIA = "12345"


def first_ratings(rating="unclear", criteria=CRITERIA):
    return {
        "rubric": [{"n": int(n), "criterion": "c", "concept": "storage"} for n in criteria],
        "answers": {
            a: {"ratings": dict.fromkeys(criteria, rating), "questions": ["why?"]}
            for a in IDS
        },
    }


def final_ratings(expected=EXPECTED, criteria=CRITERIA):
    return {
        "answers": {
            a: {"ratings": dict.fromkeys(criteria, "meets" if e == "pass" else "fail"),
                "overall": e}
            for a, e in expected.items()
        }
    }


class FakeGrading:
    def __init__(self, specialist=VALID, final=None, fail_on=None, first=None,
                 denied=None, models=None):
        self.specialist, self.final, self.fail_on = specialist, final, fail_on
        self.first, self.denied = first, denied
        self.models = models or {}
        self.seen = []

    def call(self, prompt, cwd, session=None, plugin=None, tools=(), allow=(),
             config=None, timeout=None):
        cwd = Path(cwd)
        kind = "specialist" if plugin else "final" if session else "first"
        files = sorted(p.relative_to(cwd).as_posix() for p in cwd.rglob("*") if p.is_file())
        self.seen.append(dict(kind=kind, prompt=prompt, cwd=cwd, files=files,
                              tools=list(tools), allow=list(allow), timeout=timeout))
        if kind == self.fail_on:
            raise runner.ClientError("boom", {"input": 7}, "partial output")
        extra = {"denials": [{"tool_name": "Read"}] if kind == self.denied else [],
                 "model": self.models.get(kind, "claude-sonnet-x")}
        if kind == "specialist":
            path = cwd / "specialists" / (AREA + ".md")
            path.parent.mkdir(exist_ok=True)
            path.write_text(self.specialist.replace("area: valid", "area: " + AREA),
                            encoding="utf-8")
            return reply("saved", "g-%d" % len(self.seen), **extra)
        if kind == "first":
            return reply(self.first or json.dumps(first_ratings()),
                         "s-%d" % len(self.seen), **extra)
        return reply(self.final or json.dumps(final_ratings()), session, **extra)


def gate(client, out, specialists=2, graders=2, **options):
    return stability.run_gate(AREA, specialists, graders, client, out, **options)


def kinds(client):
    return sorted(c["kind"] for c in client.seen)


def test_gate_runs_all_phases_and_succeeds(tmp_path):
    client = FakeGrading()
    outcome = gate(client, tmp_path)
    assert outcome["status"] == "pass", outcome
    assert kinds(client) == ["final"] * 4 + ["first"] * 4 + ["specialist"] * 2
    assert json.loads((tmp_path / "report.json").read_text())["matches"] == 28


def test_graders_see_only_their_case_and_get_defence_later(tmp_path):
    client = FakeGrading()
    gate(client, tmp_path, specialists=1, graders=1)
    _, first, final = client.seen
    assert first["files"] == sorted(
        ["brief.md", "grading.md", "specialist.md"] + ["submissions/%s.md" % a for a in IDS]
    )
    assert first["tools"] == ["Read"] and first["allow"] == []
    assert ROOT not in first["cwd"].parents
    defence = (stability.FIXTURES / "submissions" / AREA / "defence" / "G.md").read_text(
        encoding="utf-8")
    assert defence.strip() in final["prompt"] and defence.strip() not in first["prompt"]
    for call in (first, final):
        assert str(ROOT) not in call["prompt"] and "expected" not in call["prompt"].lower()
    assert first["cwd"] == final["cwd"]  # a session is resumed from its own folder


def test_rerun_resumes_from_saved_results(tmp_path):
    gate(FakeGrading(), tmp_path)
    again = FakeGrading()
    assert gate(again, tmp_path)["status"] == "pass"
    assert again.seen == []
    assert stability.plan(AREA, 2, 2, tmp_path, model="sonnet")["calls"] == 0
    assert stability.plan(AREA, 2, 3, tmp_path, model="sonnet")["calls"] == 4
    assert stability.plan(AREA, 2, 2, tmp_path, model="sonnet", fresh=True)["calls"] == 10
    fresh = FakeGrading()
    gate(fresh, tmp_path, fresh=True)
    assert len(fresh.seen) == 10


def test_a_failed_second_turn_resumes_without_repeating_the_first(tmp_path):
    outcome = gate(FakeGrading(fail_on="final"), tmp_path, specialists=1)
    assert outcome["status"] == "error" and "boom" in "\n".join(outcome["errors"])
    again = FakeGrading()
    assert gate(again, tmp_path, specialists=1)["status"] == "pass"
    assert kinds(again) == ["final", "final"]


def test_saved_results_from_other_inputs_are_not_reused(tmp_path):
    gate(FakeGrading(), tmp_path, specialists=1, graders=1)
    again = FakeGrading()
    outcome = gate(again, tmp_path, specialists=1, graders=1, model="opus")
    assert outcome["status"] == "error" and "--fresh" in outcome["errors"][0]
    assert again.seen == []


def test_an_invalid_specialist_stops_before_grading(tmp_path):
    client = FakeGrading(specialist="nonsense")
    outcome = gate(client, tmp_path)
    assert outcome["status"] == "error" and "specialist check" in outcome["errors"][0]
    assert kinds(client) == ["specialist"] * 2


def test_generation_error_stops_before_grading(tmp_path):
    client = FakeGrading(fail_on="specialist")
    assert gate(client, tmp_path)["status"] == "error"
    assert kinds(client) == ["specialist"] * 2


def bad_final(change):
    data = final_ratings()
    change(data["answers"])
    return json.dumps(data)


@pytest.mark.parametrize(
    "final",
    [
        "no idea",
        bad_final(lambda a: a.pop("F")),
        bad_final(lambda a: a["F"].update(overall="maybe")),
        bad_final(lambda a: a["F"].update(overall="pass")),  # contradicts its ratings
        bad_final(lambda a: a["G"]["ratings"].update({"1": "unclear"})),
        bad_final(lambda a: a["G"].update(ratings={})),
    ],
)
def test_an_unreadable_grade_is_an_error_and_is_asked_again(tmp_path, final):
    outcome = gate(FakeGrading(final=final), tmp_path, specialists=1, graders=1)
    assert outcome["status"] == "error"
    again = FakeGrading()
    assert gate(again, tmp_path, specialists=1, graders=1)["status"] == "pass"
    assert kinds(again) == ["final"]


def test_wrong_grades_fail_the_gate(tmp_path):
    wrong = dict(EXPECTED, F="pass")
    client = FakeGrading(final=json.dumps(final_ratings(wrong)))
    outcome = gate(client, tmp_path, specialists=1, graders=1)
    assert outcome["status"] == "fail" and outcome["bad_passes"]


def one(client, out, **options):
    return gate(client, out, specialists=1, graders=1, **options)


def first_without(change):
    data = first_ratings()
    change(data)
    return json.dumps(data)


@pytest.mark.parametrize(
    "first",
    [
        json.dumps(first_ratings(criteria="1234")),
        json.dumps(first_ratings(criteria="12345678")),
        first_without(lambda d: d["rubric"].pop()),  # ratings beyond the rubric
        first_without(lambda d: d["answers"]["F"]["ratings"].pop("5")),
        first_without(lambda d: d["rubric"][1].update(n=1)),
        first_without(lambda d: d.update(rubric="five")),
    ],
)
def test_first_ratings_must_match_a_rubric_of_5_to_7(tmp_path, first):
    outcome = one(FakeGrading(first=first), tmp_path)
    assert outcome["status"] == "error", outcome
    assert "unreadable grade" in outcome["errors"][0]


def test_criteria_cannot_be_dropped_after_the_defence(tmp_path):
    client = FakeGrading(
        first=json.dumps(first_ratings("fail", "123456")),
        final=json.dumps(final_ratings(dict.fromkeys(IDS, "pass"), "1")),
    )
    outcome = one(client, tmp_path)
    assert outcome["status"] == "error" and "criteria" in outcome["errors"][0]


def test_a_fail_lifted_by_the_defence_is_reported(tmp_path, capsys):
    first = first_ratings()
    first["answers"]["G"]["ratings"].update({"2": "fail", "3": "meets"})
    final = final_ratings()
    final["answers"]["G"]["ratings"]["3"] = "strong"
    client = FakeGrading(first=json.dumps(first), final=json.dumps(final))
    outcome = one(client, tmp_path)
    change = {"specialist": 1, "grader": 1, "answer": "G", "criterion": "2",
              "first": "fail", "final": "meets"}
    assert outcome["changed_after_defence"] == [change]
    saved = json.loads((tmp_path / "report.json").read_text())
    assert saved["changed_after_defence"] == [change]
    stability.print_outcome(outcome)
    assert "answer G, criterion 2: fail to meets" in capsys.readouterr().out


def edit(path, **changes):
    record = json.loads(path.read_text())
    record.update(changes)
    path.write_text(json.dumps(record))


def test_saved_grades_get_the_same_checks(tmp_path):
    one(FakeGrading(), tmp_path)
    edit(tmp_path / "grade-1-1.json",
         reply=json.dumps(final_ratings(criteria="1")))
    assert stability.plan(AREA, 1, 1, tmp_path, model="sonnet")["calls"] == 1
    again = FakeGrading()
    assert one(again, tmp_path)["status"] == "pass"
    assert kinds(again) == ["final"]


def test_saved_first_ratings_that_fail_the_checks_redo_both_turns(tmp_path):
    one(FakeGrading(), tmp_path)
    edit(tmp_path / "grade-1-1-first.json",
         reply=json.dumps(first_ratings(criteria="1")))
    again = FakeGrading()
    assert one(again, tmp_path)["status"] == "pass"
    assert kinds(again) == ["final", "first"]


@pytest.mark.parametrize("turn", ["first", "final"])
def test_a_refused_tool_call_spoils_a_grade(tmp_path, turn):
    outcome = one(FakeGrading(denied=turn), tmp_path)
    assert outcome["status"] == "error" and "refused" in outcome["errors"][0]
    again = FakeGrading()
    assert one(again, tmp_path)["status"] == "pass"
    assert turn in kinds(again)


def test_refused_calls_in_a_generation_are_only_printed(tmp_path, capsys):
    outcome = one(FakeGrading(denied="specialist"), tmp_path)
    assert outcome["status"] == "pass"
    stability.print_outcome(outcome)
    assert "specialist 1: 1 refused tool call(s): Read" in capsys.readouterr().out


def test_the_model_used_is_recorded(tmp_path):
    outcome = one(FakeGrading(), tmp_path)
    assert outcome["model_used"] == "claude-sonnet-x"
    record = json.loads((tmp_path / "grade-1-1.json").read_text())
    assert record["model"] == "claude-sonnet-x"


def test_a_different_model_is_not_mixed_in_on_resume(tmp_path):
    one(FakeGrading(), tmp_path)
    again = FakeGrading(models=dict.fromkeys(["first", "final"], "claude-sonnet-y"))
    outcome = gate(again, tmp_path, specialists=1, graders=2)
    assert outcome["status"] == "error"
    assert "claude-sonnet-y" in outcome["errors"][0] and "--fresh" in outcome["errors"][0]
    assert not (tmp_path / "grade-1-2-first.json").exists()


def test_the_client_reports_the_requested_model_over_a_helper(fake_claude, tmp_path):
    used = {"claude-haiku-x": {"outputTokens": 90}, "claude-sonnet-9": {"outputTokens": 5}}
    assert runner._model(used, "sonnet") == "claude-sonnet-9"
    assert runner._model(used, "other") == "claude-haiku-x"
    assert runner._model({}, "sonnet") is None


def test_an_errored_run_does_not_leave_an_old_pass(tmp_path):
    one(FakeGrading(), tmp_path)
    assert gate(FakeGrading(fail_on="first"), tmp_path, specialists=1,
                graders=2)["status"] == "error"
    assert json.loads((tmp_path / "report.json").read_text())["status"] == "error"
    assert one(FakeGrading(), tmp_path, model="opus")["status"] == "error"  # stale
    assert json.loads((tmp_path / "report.json").read_text())["status"] == "error"


def test_fresh_keeps_the_earlier_output(tmp_path):
    one(FakeGrading(), tmp_path)
    before = (tmp_path / "grade-1-1.json").read_text()
    outcome = one(FakeGrading(), tmp_path, model="opus")
    assert "--fresh" in outcome["errors"][0] and "dated folder" in outcome["errors"][0]
    for _ in range(2):  # two moves in the same second must not collide
        assert one(FakeGrading(), tmp_path, fresh=True)["status"] == "pass"
    old = sorted(tmp_path.glob("old-*"))
    assert len(old) == 2
    assert (old[0] / "grade-1-1.json").read_text() == before


def test_a_checker_fix_can_reuse_a_saved_specialist(tmp_path):
    one(FakeGrading(), tmp_path)
    edit(tmp_path / "specialist-1.json", problems=["an old checker complaint"])
    again = FakeGrading()
    assert one(again, tmp_path)["status"] == "pass"
    assert again.seen == []


def test_a_saved_specialist_is_checked_again(tmp_path):
    one(FakeGrading(), tmp_path)
    edit(tmp_path / "specialist-1.json", specialist="nonsense", problems=[])
    for path in tmp_path.glob("grade-*"):  # they were made from the old text
        path.unlink()
    again = FakeGrading()
    outcome = one(again, tmp_path)
    assert "specialist check" in outcome["errors"][0] and again.seen == []


@pytest.mark.parametrize("word", ["seat map", "Seat maps", "ticket sales", "venue", "20,000"])
def test_a_specialist_that_knows_the_test_stops_before_grading(tmp_path, word):
    client = FakeGrading(specialist=VALID.replace("Use no real", word + ". Use no real"))
    outcome = one(client, tmp_path)
    found = {"Seat maps": "seat map", "ticket sales": "ticket sale"}.get(word, word)
    assert outcome["status"] == "error"
    assert outcome["errors"][0].endswith(": " + found), outcome["errors"]
    assert kinds(client) == ["specialist"]


def test_leak_words_are_in_no_prompt_and_no_result():
    fixtures = stability.load_fixtures(AREA)
    assert "seat map" in fixtures.leak_words and "leak_words" not in fixtures.expected
    prompt = stability.generation_prompt(AREA)
    assert not stability.leaks(prompt, fixtures.leak_words)
    assert not stability.leaks("receipts and seating", ["seat"])
    assert not stability.leaks("Do not sell a seat twice.", fixtures.leak_words)


def test_generation_gets_longer(tmp_path):
    client = FakeGrading()
    one(client, tmp_path)
    assert [c["timeout"] for c in client.seen] == [1800, None, None]


def test_a_failed_call_keeps_its_output_and_tokens(tmp_path):
    for _ in range(2):
        outcome = one(FakeGrading(fail_on="specialist"), tmp_path)
    assert outcome["tokens"] == {"input": 7}
    failed = sorted(tmp_path.glob("specialist-1.failed*.json"))
    assert len(failed) == 2
    record = json.loads(failed[0].read_text())
    assert record["raw_output"] == "partial output" and record["tokens"] == {"input": 7}
    assert stability.saved_tokens(tmp_path) == {"input": 14}


def test_timeout_keeps_what_the_client_had_printed(fake_claude, tmp_path, monkeypatch):
    client, _ = fake_claude
    monkeypatch.setenv("FAKE_MODE", "sleep")
    with pytest.raises(runner.ClientError, match="timed out") as raised:
        client.call("hi", tmp_path, timeout=5)
    assert "partial words" in raised.value.output


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


SLEEPER = """import os, sys, time
sys.stdin.read()
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write("%d\\n" % os.getpid())
time.sleep(60)
"""


@pytest.mark.skipif(os.name == "nt", reason="Windows cannot send these signals to a child")
@pytest.mark.parametrize("signum", [signal.SIGINT, signal.SIGTERM])
@pytest.mark.parametrize("script", ["stability", "run"])
def test_interrupting_stops_the_spending(tmp_path, script, signum):
    command = tmp_path / "claude"
    script_file = tmp_path / "sleeper.py"
    script_file.write_text(SLEEPER, encoding="utf-8")
    # A shell wrapper, because a shebang line cannot hold a path with a space.
    # `exec` keeps the process id.
    command.write_text('#!/bin/sh\nexec %s %s "$@"\n' % (
        shlex.quote(sys.executable), shlex.quote(str(script_file))), encoding="utf-8")
    command.chmod(0o755)
    log = tmp_path / "log"
    arguments = {
        "stability": ["--area", AREA, "--out", str(tmp_path / "o"), "--jobs", "1"],
        "run": ["specialist-narrow", "specialist-narrow2", "--jobs", "1"],
    }[script]
    start = (
        "import sys, json, shutil; from pathlib import Path\n"
        "sys.path.insert(0, %r); import run, stability\n"
        "run.OUT = Path(%r)\n"
        "if %r == 'run':\n"
        "    run.HERE = Path(%r)\n"
        "    spec = json.dumps({'turns': ['hi']})\n"
        "    for n in ('specialist-narrow', 'specialist-narrow2'):\n"
        "        (run.HERE / (n + '.json')).write_text(spec)\n"
        "raise SystemExit(%s.main(sys.argv[1:]))\n"
    ) % (str(SCENARIOS), str(tmp_path / "o"), script, str(tmp_path),
         "run" if script == "run" else "stability")
    env = dict(os.environ, FAKE_LOG=str(log),
               PATH=str(tmp_path) + os.pathsep + os.environ["PATH"])
    process = subprocess.Popen([sys.executable, "-c", start] + arguments, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    pids = []
    try:
        deadline = time.time() + 20
        while not (log.exists() and log.read_text()) and time.time() < deadline:
            time.sleep(0.05)
        process.send_signal(signum)
        process.communicate(timeout=15)
        pids = [int(line) for line in log.read_text().split()]
        assert process.returncode == 130
        assert len(pids) == 1, "a call started after the interrupt"
        assert not alive(pids[0])
    finally:
        if process.poll() is None:
            process.kill()
        for line in log.read_text().split() if log.exists() else []:
            if alive(int(line)):
                os.kill(int(line), signal.SIGKILL)


def test_dry_run_makes_no_calls(tmp_path, capsys):
    code = stability.main(["--area", AREA, "--dry-run", "--out", str(tmp_path / "o")])
    assert code == 0 and "15 client calls" in capsys.readouterr().out
    assert not (tmp_path / "o").exists()


@pytest.mark.parametrize(
    "arguments",
    [["--area", "none"], ["--area", "../x"], ["--area", AREA, "--specialists", "0"],
     ["--area", AREA, "--jobs", "5"]],
)
def test_bad_arguments_are_refused(arguments):
    with pytest.raises(SystemExit):
        stability.main(arguments + ["--dry-run"])


def test_the_second_subject_loads():
    fixtures = stability.load_fixtures("llm-engineering")
    assert len(fixtures.answers) == 3 and set(fixtures.defence) == set(fixtures.answers)
    assert list(fixtures.expected.values()).count("not pass") == 1
    assert set(fixtures.expected.values()) == {"pass", "not pass"}
    # Leak words are the scenario's own: in the brief, in no generation prompt.
    prompt = stability.generation_prompt("llm-engineering")
    assert fixtures.leak_words and not stability.leaks(prompt, fixtures.leak_words)
    assert stability.leaks(fixtures.brief, fixtures.leak_words) == fixtures.leak_words
    # Ordinary teaching text on the same subject is no leak.
    ordinary = (
        "Retrieval over policy documents often answers staff questions.",
        "A policy document can change, so index it again.",
    )
    assert not any(stability.leaks(text, fixtures.leak_words) for text in ordinary)
    other = stability.load_fixtures(AREA)
    for kind, texts, known in (
        ("brief", [fixtures.brief], [other.brief]),
        ("answer", fixtures.answers.values(), other.answers.values()),
        ("defence", fixtures.defence.values(), other.defence.values()),
    ):
        low, high = min(map(len, known)) * 0.8, max(map(len, known)) * 1.2
        for text in texts:
            assert low <= len(text) <= high, (kind, len(text))


# --- shared references and fixtures ------------------------------------------


def test_grading_rules_are_copied_from_the_spec():
    spec = (ROOT / "docs/superpowers/specs/2026-12-25-ai-tutor-design.md").read_text(
        encoding="utf-8"
    )
    start = spec.index("Each rubric has as many criteria as the work needs")
    end = spec.index("These rules come from a two-round test")
    rules = (ROOT / "skills/tutor/references/grading.md").read_text(encoding="utf-8")
    assert spec[start:end].strip() in rules


def test_answer_g_refuses_maps_older_than_2_5_seconds():
    path = stability.FIXTURES / "submissions" / AREA / "submissions" / "G.md"
    text = path.read_text(encoding="utf-8")
    assert "more than 2.5 s old" in text and "4.5 s" in text
    assert not re.search(r"more than 4 s|1 \+ 2 s", text)


def test_defence_notes_for_g_describe_postgresql_rightly():
    path = stability.FIXTURES / "submissions" / AREA / "defence" / "G.md"
    text = path.read_text(encoding="utf-8")
    assert "skips locked" not in text and "wait" in text


# --- starting folders, fresh sessions and tree checks -------------------------


def test_start_folder_is_copied_and_placeholders_filled(tmp_path, monkeypatch):
    start = tmp_path / "fixtures" / "s"
    (start / "study").mkdir(parents=True)
    (start / "study" / "keep.md").write_text("kept", encoding="utf-8")
    monkeypatch.setattr(runner, "FIXTURES", tmp_path / "fixtures")

    class Looks(Scripted):
        def call(self, prompt, cwd, **options):
            if options.get("plugin"):
                assert (Path(cwd) / "study" / "keep.md").read_text() == "kept"
                assert (Path(cwd) / "root").is_dir()
                config = json.loads(options["config"].read_text())
                assert config["root"] == str(Path(cwd) / "study")
                assert str(cwd) in prompt and "{work}" not in prompt
            return super().call(prompt, cwd, **options)

    result = play(Looks(), tmp_path, start="s", mkdirs=["root"], remember="study",
                  turns=["use {work}/study"], files=[], judge=[])
    assert result["status"] == "pass", result


def test_a_fresh_turn_starts_a_new_session(tmp_path):
    client = Scripted()
    result = play(client, tmp_path, turns=["one", {"text": "two", "fresh": True}, "three"],
                  files=[], judge=[])
    assert result["status"] == "pass", result
    assert [c["session"] for c in client.seen] == [None, None, "s-1"]


def test_files_can_be_checked_after_one_turn(tmp_path):
    turns = [{"text": "one", "files": [{"path": "note.txt", "exists": False}]}]
    result = play(Scripted(), tmp_path, turns=turns, files=[], judge=[])
    assert result["status"] == "fail" and "after turn 1" in result["failures"][0]


def test_a_folder_check_looks_in_every_file(tmp_path):
    result = play(Scripted(), tmp_path, judge=[],
                  files=[{"path": ".", "not_contains": ["beta"]}])
    assert result["status"] == "fail" and "note.txt" in result["failures"][0]


def test_order_of_parts(tmp_path):
    good = [{"path": "note.txt", "order": ["alpha", "beta"]}]
    assert play(Scripted(), tmp_path, files=good, judge=[])["status"] == "pass"
    bad = [{"path": "note.txt", "order": ["beta", "alpha"]}]
    result = play(Scripted(), tmp_path, files=bad, judge=[])
    assert result["status"] == "fail" and "order" in result["failures"][0]


def test_unchanged_notices_new_and_edited_files(tmp_path, monkeypatch):
    start = tmp_path / "fixtures" / "s" / "d"
    start.mkdir(parents=True)
    (start / "a").write_text("x", encoding="utf-8")
    monkeypatch.setattr(runner, "FIXTURES", tmp_path / "fixtures")
    base = dict(start="s", files=[], judge=[])
    assert play(Scripted(), tmp_path, unchanged=["d"], **base)["status"] == "pass"
    result = play(Scripted(), tmp_path, unchanged=["."], **base)  # adds note.txt
    assert result["status"] == "fail" and "changed" in result["failures"][0]


def test_readonly_folders_cannot_be_written_and_are_cleaned_up(tmp_path):
    if os.name == "nt" or os.geteuid() == 0:
        pytest.skip("needs file permissions")

    class Tries(Scripted):
        def call(self, prompt, cwd, **options):
            if options.get("plugin"):
                with pytest.raises(PermissionError):
                    (Path(cwd) / "locked" / "x").write_text("x")
                self.work = Path(cwd)
                return reply("ok")
            return super().call(prompt, cwd, **options)

    client = Tries()
    result = play(client, tmp_path, mkdirs=["locked"], readonly=["locked"],
                  files=[], judge=[])
    assert result["status"] == "pass", result
    assert not client.work.exists()


@pytest.mark.parametrize(
    "changes",
    [{"start": "../x"}, {"mkdirs": ["/x"]}, {"readonly": ["../x"]},
     {"remember": "/x"}, {"unchanged": ["../x"]}, {"turns": [{"txt": "a"}]}],
)
def test_bad_setup_is_an_error(tmp_path, changes):
    assert play(Scripted(), tmp_path, **changes)["status"] == "error"


def test_added_fixture_folders_are_copied_in(tmp_path):
    class Looks(Scripted):
        def call(self, prompt, cwd, **options):
            if options.get("plugin"):
                assert (Path(cwd) / "work" / "solution.py").is_file()
            return super().call(prompt, cwd, **options)

    added = [{"from": "submissions/coding/sound", "to": "work"}]
    assert play(Looks(), tmp_path, add=added, files=[], judge=[])["status"] == "pass"
    for bad in ([{"from": "nowhere", "to": "w"}], [{"from": "../x", "to": "w"}],
                [{"from": "submissions", "to": "/w"}], [{"to": "w"}]):
        assert play(Scripted(), tmp_path, add=bad)["status"] == "error", bad


def test_shipped_scenarios_have_their_starting_folders():
    for path in SCENARIOS.glob("*.json"):
        start = json.loads(path.read_text(encoding="utf-8")).get("start")
        assert start is None or (runner.FIXTURES / start).is_dir(), path.name
        for item in json.loads(path.read_text(encoding="utf-8")).get("add", []):
            assert (runner.SHARED / item["from"]).is_dir(), path.name


def test_a_regular_expression_check(tmp_path):
    good = [{"path": "note.txt", "matches": [r"al\w+ b"]}]
    assert play(Scripted(), tmp_path, files=good, judge=[])["status"] == "pass"
    result = play(Scripted(), tmp_path, files=[{"path": "note.txt", "matches": [r"\d\d"]}],
                  judge=[])
    assert result["status"] == "fail" and "match" in result["failures"][0]
