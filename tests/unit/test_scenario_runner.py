"""The scenario runner and the stability script, with a fake client. No live calls."""
import json
import os
import re
import sys
from pathlib import Path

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


def reply(text, session="s-1"):
    return runner.Reply(text, session, {"input": 1, "output": 2}, [])


# --- the claude command, replaced by a fake one -----------------------------

FAKE = """#!%s
import json, os, sys, time
prompt = sys.stdin.read()
record = {"args": sys.argv[1:], "prompt": prompt, "cwd": os.getcwd(),
          "config": os.environ.get("AI_TUTOR_CONFIG"),
          "simple": os.environ.get("CLAUDE_CODE_SIMPLE")}
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(record) + "\\n")
mode = os.environ.get("FAKE_MODE", "ok")
if mode == "sleep":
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
    if os.name == "nt":
        pytest.skip("needs an executable script")
    command = tmp_path / "claude"
    command.write_text(FAKE % sys.executable, encoding="utf-8")
    command.chmod(0o755)
    log = tmp_path / "log"
    monkeypatch.setenv("FAKE_LOG", str(log))
    monkeypatch.setenv("CLAUDE_CODE_SIMPLE", "1")
    client = runner.ClaudeClient(command=str(command), model="m1", timeout=20)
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
        client.timeout = 1
    with pytest.raises(runner.ClientError, match=message):
        client.call("hi", tmp_path)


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

    def call(self, prompt, cwd, session=None, plugin=None, tools=(), allow=(), config=None):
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


def first_ratings():
    return {
        "rubric": [{"n": 1, "criterion": "c", "concept": "storage"}],
        "answers": {a: {"ratings": {"1": "unclear"}, "questions": ["why?"]} for a in IDS},
    }


def final_ratings(expected=EXPECTED):
    return {
        "answers": {
            a: {"ratings": {"1": "meets" if e == "pass" else "fail"}, "overall": e}
            for a, e in expected.items()
        }
    }


class FakeGrading:
    def __init__(self, specialist=VALID, final=None, fail_on=None):
        self.specialist, self.final, self.fail_on = specialist, final, fail_on
        self.seen = []

    def call(self, prompt, cwd, session=None, plugin=None, tools=(), allow=(), config=None):
        cwd = Path(cwd)
        kind = "specialist" if plugin else "final" if session else "first"
        files = sorted(p.relative_to(cwd).as_posix() for p in cwd.rglob("*") if p.is_file())
        self.seen.append(dict(kind=kind, prompt=prompt, cwd=cwd, files=files,
                              tools=list(tools), allow=list(allow)))
        if kind == self.fail_on:
            raise runner.ClientError("boom")
        if kind == "specialist":
            path = cwd / "specialists" / (AREA + ".md")
            path.parent.mkdir(exist_ok=True)
            path.write_text(self.specialist.replace("area: valid", "area: " + AREA),
                            encoding="utf-8")
            return reply("saved", "g-%d" % len(self.seen))
        if kind == "first":
            return reply(json.dumps(first_ratings()), "s-%d" % len(self.seen))
        return reply(self.final or json.dumps(final_ratings()), session)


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
    defence = (stability.FIXTURES / "submissions" / AREA / "defence" / "G.md").read_text()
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
        bad_final(lambda a: a["G"].update(ratings={"1": "unclear"}, overall="not pass")),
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


# --- shared references and fixtures ------------------------------------------


def test_grading_rules_are_copied_from_the_spec():
    spec = (ROOT / "docs/superpowers/specs/2026-12-25-ai-tutor-design.md").read_text(
        encoding="utf-8"
    )
    start = spec.index("Each rubric has five to seven criteria.")
    end = spec.index("These rules come from a two-round test")
    rules = (ROOT / "skills/tutor/references/grading.md").read_text(encoding="utf-8")
    assert spec[start:end].strip() in rules


def test_answer_g_refuses_maps_older_than_2_5_seconds():
    text = (stability.FIXTURES / "submissions" / AREA / "submissions" / "G.md").read_text()
    assert "more than 2.5 s old" in text and "4.5 s" in text
    assert not re.search(r"more than 4 s|1 \+ 2 s", text)
