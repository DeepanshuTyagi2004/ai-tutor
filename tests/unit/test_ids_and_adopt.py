import json

import pytest

from test_promotion import fails, ok, subject  # also puts the scripts folder on sys.path
from test_store import root, run  # noqa: F401
from test_store import isolated  # noqa: F401
from ai_tutor import rules, specialist, store
from test_specialist import change

BAD = ["h;$(id)", "Caching", "a_b", "-a", "a-", "a--b", "a b", "../x", "café", ""]


@pytest.mark.parametrize("bad", BAD)
def test_specialist_check_rejects_a_bad_concept_id(bad):
    text = change("`http-basics`   |", "%s |" % bad)
    assert specialist.check(text)


@pytest.mark.parametrize("bad", ["h;$(id)", "a--b", "A"])
def test_specialist_check_names_the_rule(bad):
    text = change("`http-basics`   |", "%s |" % bad)
    assert "single hyphens" in "\n".join(specialist.check(text))


COMMANDS = [
    ("concept", "add", "{id}", "--name", "X", "--specialist", "sd"),
    ("concept", "add", "x", "--name", "X", "--specialist", "{id}"),
    ("concept", "add", "x", "--name", "X", "--specialist", "sd", "--requires", "{id}"),
    ("concept", "set-target", "{id}", "2"),
    ("place", "{id}", "1", "--source", "review.md", "--session", "{session}"),
    ("evidence", "add", "{id}", "--kind", "recall", "--result", "pass",
     "--source", "review.md", "--session", "{session}"),
    ("promote", "{id}", "--session", "{session}"),
    ("review", "{id}", "--result", "pass", "--source", "review.md",
     "--session", "{session}"),
    ("misconception", "add", "{id}", "text"),
    ("misconception", "resolve", "{id}", "text"),
    ("specialist", "check", "{id}"),
]


@pytest.mark.parametrize("command", COMMANDS, ids=lambda c: "-".join(c[:2]))
def test_every_command_rejects_a_bad_id(subject, command):
    session = ok(subject, "session", "new")["session"]
    args = [a.format(id="h;$(id)", session=session) for a in command]
    error = fails(subject, *args)
    assert "single hyphens" in error


def test_validate_reports_a_bad_id_edited_into_the_state():
    state = {"sessions": [], "evidence": [], "concepts": {}}
    rules.add_concept(state, "ok-1", "X", "sd")
    state["concepts"]["h;x"] = dict(state["concepts"]["ok-1"])
    assert "single hyphens" in "\n".join(rules.validate(state))


# --- init --adopt ---------------------------------------------------------

FOLDERS = ["assignments", "interviews", "lessons", "sessions", "specialists", "tests"]


def started_without_python(root):
    folder = root / "system-design"
    (folder / "sessions").mkdir(parents=True)
    (folder / "profile.md").write_text("# Profile\n", encoding="utf-8")
    (folder / "sessions" / "2026-12-01-1.md").write_text("note", encoding="utf-8")
    return folder


def tree(folder):
    return {
        p.relative_to(folder).as_posix(): p.read_bytes() if p.is_file() else None
        for p in folder.rglob("*")
    }


def init(root, *extra):
    return run("init", "System Design", "--root", root, *extra, cwd=root.parent)


def test_adopt_adds_only_state_and_missing_folders(root):
    folder = started_without_python(root)
    before = tree(folder)
    result = init(root, "--adopt")
    assert result.returncode == 0, result.stderr
    reply = json.loads(result.stdout)
    assert reply["folder"] == str(folder.resolve()) and reply["root_remembered"]
    after = tree(folder)
    assert {k: after[k] for k in before} == before
    assert set(after) - set(before) == {"state.json"} | (set(FOLDERS) - {"sessions"})
    assert store.load(folder)["concepts"] == {}
    assert store.load(folder)["subject"] == "system-design"
    assert store.remembered_root() == root.resolve()


@pytest.mark.parametrize(
    "prepare,expected",
    [
        (lambda f: None, "no folder"),
        (lambda f: f.mkdir(), "profile.md"),
        (lambda f: f.write_text("x"), "no folder"),
        (lambda f: (f.mkdir(), (f / "profile.md").mkdir()), "profile.md"),
        (lambda f: (f.mkdir(), (f / "profile.md").write_text("p"),
                    (f / "state.json").write_text("{")), "already has state.json"),
        (lambda f: (f.mkdir(), (f / "profile.md").write_text("p"),
                    (f / "state.json.bak").write_text("{}")), "state.json.bak"),
        (lambda f: (f.mkdir(), (f / "profile.md").write_text("p"),
                    (f / "lessons").write_text("x")), "lessons"),
    ],
    ids=["absent", "no-profile", "file", "profile-folder", "has-state", "has-backup",
         "folder-is-file"],
)
def test_adopt_refuses_every_other_case(root, prepare, expected):
    folder = root / "system-design"
    prepare(folder)
    before = tree(root)
    result = init(root, "--adopt")
    assert result.returncode == 1 and result.stdout == ""
    assert expected in result.stderr and "Traceback" not in result.stderr
    assert tree(root) == before
    assert store.remembered_root() is None


def test_plain_init_mentions_adopt_only_when_it_applies(root):
    started_without_python(root)
    before = tree(root)
    result = init(root)
    assert result.returncode == 1 and "--adopt" in result.stderr
    assert tree(root) == before
    assert init(root, "--adopt").returncode == 0
    result = init(root)
    assert result.returncode == 1 and "--adopt" not in result.stderr
