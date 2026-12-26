import errno
import json
import os
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "tutor" / "scripts"
SCRIPT = SCRIPTS / "tutor.py"
sys.path.insert(0, str(SCRIPTS))

from ai_tutor import store  # noqa: E402
from ai_tutor.store import TutorError  # noqa: E402


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Never touch the real config file, and ignore the caller's overrides."""
    monkeypatch.setenv("AI_TUTOR_CONFIG", str(tmp_path / "config" / "config.json"))
    monkeypatch.delenv("AI_TUTOR_TODAY", raising=False)


@pytest.fixture
def root(tmp_path):
    path = tmp_path / "learning"
    path.mkdir()
    return path


@pytest.fixture
def subject(root):
    return store.init_subject(root, "System Design")


def run(*args, cwd, env=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT)] + [str(a) for a in args],
        cwd=str(cwd),
        env=dict(os.environ, **(env or {})),
        capture_output=True,
        encoding="utf-8",
    )


def symlink(link, target):
    """Create a symlink, or skip the test where that is not permitted."""
    try:
        link.symlink_to(target, target_is_directory=target.is_dir())
    except OSError as error:
        # 1314: Windows without developer mode or administrator rights.
        denied = error.errno in (errno.EPERM, errno.EACCES)
        if not denied and getattr(error, "winerror", None) != 1314:
            raise
        pytest.skip("creating a symlink is not permitted")


def state_bytes(folder):
    return (folder / "state.json").read_bytes()


def add_concept(folder, name):
    with store.edit(folder) as state:
        state["concepts"][name] = {"name": name}


# --- slugs ---------------------------------------------------------------


@pytest.mark.parametrize(
    "name,slug",
    [
        ("System Design", "system-design"),
        ("C", "c"),
        ("C++", "cplusplus"),
        ("C#", "csharp"),
        ("गणित", "गणित"),
        ("../../etc", "etc"),
        ("..\\..\\Windows", "windows"),
        ("console", "console"),
    ],
)
def test_slugify(name, slug):
    assert store.slugify(name) == slug


@pytest.mark.parametrize("name", ["!!!", "", "  ", "..", "\u0301"])
def test_slugify_rejects_name_without_letters(name):
    with pytest.raises(TutorError):
        store.slugify(name)


@pytest.mark.parametrize("name", ["con", "NUL", "Aux", "prn", "com1", "LPT9", "com¹", "(con)"])
def test_slugify_rejects_windows_reserved_names(name):
    with pytest.raises(TutorError):
        store.slugify(name)


def test_slugify_limits_length():
    assert store.slugify("a" * 200) == "a" * 80
    assert store.slugify("a" * 79 + " bcd") == "a" * 79


# --- init ----------------------------------------------------------------


def test_init_creates_state(root):
    folder = store.init_subject(root, "System Design")
    assert folder == root.resolve() / "system-design"
    assert store.load(folder) == {
        "schema": 1,
        "subject": "system-design",
        "concepts": {},
        "evidence": [],
        "sessions": [],
    }


def test_init_works_with_spaces_in_root(tmp_path):
    spaced = tmp_path / "my learning गणित"
    spaced.mkdir()
    result = run("init", "गणित", "--root", spaced, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    folder = Path(json.loads(result.stdout)["folder"])
    assert folder == spaced.resolve() / "गणित"
    assert store.load(folder)["subject"] == "गणित"


@pytest.mark.parametrize("name", ["System Design", "system design!", "SYSTEM-DESIGN"])
def test_init_refuses_existing_folder(root, subject, name):
    before = state_bytes(subject)
    with pytest.raises(TutorError) as error:
        store.init_subject(root, name)
    assert str(subject) in str(error.value)
    assert state_bytes(subject) == before
    assert sorted(p.name for p in subject.iterdir()) == ["state.json", "tests"]


def test_init_refuses_existing_file_with_the_slug(root):
    (root / "c").write_text("notes", encoding="utf-8")
    with pytest.raises(TutorError):
        store.init_subject(root, "C")
    assert (root / "c").read_text(encoding="utf-8") == "notes"


def test_init_refuses_missing_root(tmp_path):
    with pytest.raises(TutorError):
        store.init_subject(tmp_path / "nowhere", "System Design")
    assert not (tmp_path / "nowhere").exists()


def test_failed_init_leaves_no_folder(root, monkeypatch):
    def fail(*args):
        raise OSError("disk full")

    monkeypatch.setattr(store.os, "replace", fail)
    with pytest.raises(OSError):
        store.init_subject(root, "System Design")
    assert list(root.iterdir()) == []


# --- config --------------------------------------------------------------


def test_config_holds_only_the_root(tmp_path, root):
    result = run("init", "System Design", "--root", "learning", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["root_remembered"] is True
    config = tmp_path / "config" / "config.json"
    assert json.loads(config.read_text(encoding="utf-8")) == {"root": str(root.resolve())}
    assert store.remembered_root() == root.resolve()


def test_unwritable_config_does_not_fail_init(tmp_path, root):
    (tmp_path / "blocker").write_text("", encoding="utf-8")
    env = {"AI_TUTOR_CONFIG": str(tmp_path / "blocker" / "config.json")}
    result = run("init", "System Design", "--root", root, cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["root_remembered"] is False
    assert (root / "system-design" / "state.json").is_file()


@pytest.mark.parametrize(
    "text",
    ["", "{", "[]", '{"root": 3}', '{"root": "relative"}', '{"root": "/no/such/folder"}'],
)
def test_unusable_config_is_ignored(tmp_path, text):
    config = tmp_path / "config" / "config.json"
    config.parent.mkdir()
    config.write_text(text, encoding="utf-8")
    assert store.remembered_root() is None


# --- find ----------------------------------------------------------------


def test_find_prefers_cwd_then_children_then_remembered_root(tmp_path, root, subject):
    other = tmp_path / "other"
    other.mkdir()
    child = store.init_subject(other, "Rust")
    empty = tmp_path / "empty"
    empty.mkdir()
    assert store.remember_root(root)

    assert store.find_subjects(subject) == [subject]
    assert store.find_subjects(other) == [child]
    assert store.find_subjects(empty) == [subject]


def test_find_ignores_unrelated_state_files(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (project / "state.json").write_text('{"version": 4}', encoding="utf-8")
    assert store.find_subjects(project) == []


@pytest.mark.parametrize("from_remembered_root", [False, True])
def test_find_skips_a_child_it_cannot_read(tmp_path, root, subject, from_remembered_root):
    locked = root / "locked"
    locked.mkdir()
    locked.chmod(0)
    try:
        try:
            list(locked.iterdir())
        except PermissionError:
            pass
        else:
            pytest.skip("chmod does not block access (Windows or root)")
        if from_remembered_root:
            assert store.remember_root(root)
            assert store.find_subjects(tmp_path / "config") == [subject]
        else:
            assert store.find_subjects(root) == [subject]
    finally:
        locked.chmod(0o700)


def test_find_keeps_damaged_subjects(subject):
    (subject / "state.json").write_text("{", encoding="utf-8")
    assert store.find_subjects(subject) == [subject]


def test_find_command(tmp_path, root, subject):
    result = run("find", cwd=root)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "version": "0.3.3",
        "subjects": [str(subject)], "unsafe": [], "remembered_root": None,
    }

    store.remember_root(root)
    result = run("find", cwd=tmp_path)
    assert json.loads(result.stdout) == {
        "version": "0.3.3",
        "subjects": [str(subject)],
        "unsafe": [],
        "remembered_root": str(root.resolve()),
    }


# A folder name from disk that would put shell text into a command.
@pytest.mark.parametrize("name", ["a$(id)", "a`id`", 'a"b', "a\nb", "a\rb", "a\\b"])
def test_find_lists_unsafe_folders_apart(root, subject, name):
    if os.name == "nt" and name not in ("a$(id)", "a`id`"):
        pytest.skip("Windows does not allow this in a file name")
    other = store.init_subject(root, "Other")
    unsafe = other.rename(root / name)
    result = run("find", cwd=root)
    assert result.returncode == 0, result.stderr
    found = json.loads(result.stdout)
    assert found["subjects"] == [str(subject)]
    assert found["unsafe"] == [str(unsafe.resolve())]


def test_find_reports_an_unsafe_current_folder(tmp_path, subject):
    unsafe = subject.rename(tmp_path / "a$b")
    found = json.loads(run("find", cwd=unsafe).stdout)
    assert (found["subjects"], found["unsafe"]) == ([], [str(unsafe.resolve())])


def test_find_looks_past_unsafe_folders_to_the_remembered_root(tmp_path, subject):
    store.remember_root(subject.parent)
    nearby = tmp_path / "nearby"
    nearby.mkdir()
    unsafe = store.init_subject(nearby, "Other").rename(nearby / "a$b")
    store.remember_root(subject.parent)
    found = json.loads(run("find", cwd=nearby).stdout)
    assert (found["subjects"], found["unsafe"]) == ([str(subject)], [str(unsafe.resolve())])


# PowerShell also ends a quoted string at a curly double quote.
@pytest.mark.parametrize("quote", ["\u201c", "\u201d", "\u201e"])
def test_curly_double_quotes_are_unsafe(quote):
    assert not store.is_safe_path("a" + quote + "b")


# --- load, save, locking -------------------------------------------------


def test_moved_folder_still_loads(tmp_path, subject):
    moved = tmp_path / "elsewhere"
    subject.rename(moved)
    assert store.load(moved)["subject"] == "system-design"


def test_load_refuses_a_folder_without_state(tmp_path):
    with pytest.raises(TutorError):
        store.load(tmp_path)
    with pytest.raises(TutorError):
        with store.edit(tmp_path):
            pass
    assert not (tmp_path / "state.json").exists()
    assert not (tmp_path / "state.lock").exists()


def test_save_keeps_one_backup(subject):
    add_concept(subject, "one")
    previous = state_bytes(subject)
    add_concept(subject, "two")
    assert (subject / "state.json.bak").read_bytes() == previous
    assert sorted(p.name for p in subject.iterdir()) == ["state.json", "state.json.bak", "tests"]


def test_edit_without_changes_keeps_the_backup(subject):
    add_concept(subject, "one")
    backup = (subject / "state.json.bak").read_bytes()
    with store.edit(subject):
        pass
    assert (subject / "state.json.bak").read_bytes() == backup


def test_exception_in_edit_saves_nothing(subject):
    before = state_bytes(subject)
    with pytest.raises(RuntimeError):
        with store.edit(subject) as state:
            state["subject"] = "changed"
            raise RuntimeError
    assert state_bytes(subject) == before
    assert not (subject / "state.lock").exists()


@pytest.mark.parametrize(
    "key,value",
    [("concepts", []), ("schema", 2), ("subject", None), ("evidence", float("nan"))],
)
def test_edit_refuses_to_save_bad_state(subject, key, value):
    before = state_bytes(subject)
    with pytest.raises(TutorError):
        with store.edit(subject) as state:
            state[key] = value
    assert state_bytes(subject) == before


def test_interrupted_write_leaves_old_state(subject, monkeypatch):
    before = state_bytes(subject)

    def fail(*args):
        raise OSError("power cut")

    monkeypatch.setattr(store.os, "replace", fail)
    with pytest.raises(OSError):
        add_concept(subject, "one")
    assert state_bytes(subject) == before
    assert sorted(p.name for p in subject.iterdir()) == ["state.json", "tests"]


def test_save_retries_when_the_file_is_briefly_in_use(subject, monkeypatch):
    real, failures = os.replace, [PermissionError(), PermissionError()]

    def flaky(*args):
        if failures:
            raise failures.pop()
        real(*args)

    monkeypatch.setattr(store.os, "replace", flaky)
    add_concept(subject, "one")
    assert "one" in store.load(subject)["concepts"]


@pytest.mark.parametrize(
    "content",
    [b"{", b"", b"\xff\xfe", b"[]", b"{}", b'{"schema": "1"}',
     b'{"schema": 1, "subject": "s", "concepts": [], "evidence": [], "sessions": []}'],
)
def test_damaged_state_is_refused(subject, content):
    add_concept(subject, "one")
    add_concept(subject, "two")
    (subject / "state.json").write_bytes(content)
    backup = (subject / "state.json.bak").read_bytes()

    with pytest.raises(TutorError, match=r"state\.json\.bak"):
        store.load(subject)
    with pytest.raises(TutorError, match=r"state\.json\.bak"):
        add_concept(subject, "three")

    assert state_bytes(subject) == content
    assert (subject / "state.json.bak").read_bytes() == backup


def test_newer_schema_is_refused(subject):
    path = subject / "state.json"
    path.write_text('{"schema": 2}', encoding="utf-8")
    with pytest.raises(TutorError, match="update the plugin"):
        store.load(subject)
    with pytest.raises(TutorError, match="update the plugin"):
        add_concept(subject, "one")
    assert path.read_text(encoding="utf-8") == '{"schema": 2}'


def test_state_is_utf8_in_any_locale(subject):
    code = (
        "import sys; sys.path.insert(0, sys.argv[1])\n"
        "from pathlib import Path; from ai_tutor import store\n"
        "with store.edit(Path(sys.argv[2])) as s: s['concepts']['g'] = '\\u0917'\n"
    )
    env = dict(os.environ, LC_ALL="en_US.ISO8859-1", PYTHONUTF8="0")
    subprocess.run([sys.executable, "-c", code, str(SCRIPTS), str(subject)], env=env, check=True)
    assert "ग" in state_bytes(subject).decode("utf-8")


def test_symlinked_state_is_not_written_through(tmp_path, subject):
    outside = tmp_path / "outside.json"
    outside.write_bytes(state_bytes(subject))
    before = outside.read_bytes()
    (subject / "state.json").unlink()
    symlink(subject / "state.json", outside)
    add_concept(subject, "one")
    assert outside.read_bytes() == before
    assert "one" in store.load(subject)["concepts"]


WORKER = """
import sys; sys.path.insert(0, sys.argv[1])
from pathlib import Path
from ai_tutor import store
for i in range(20):
    with store.edit(Path(sys.argv[2])) as state:
        state["concepts"]["%s-%d" % (sys.argv[3], i)] = {}
"""


def test_two_processes_keep_both_changes(subject):
    workers = [
        subprocess.Popen([sys.executable, "-c", WORKER, str(SCRIPTS), str(subject), name])
        for name in ("a", "b")
    ]
    assert [w.wait(timeout=60) for w in workers] == [0, 0]
    assert len(store.load(subject)["concepts"]) == 40


def make_lock(path, age):
    path.write_text("someone else", encoding="utf-8")
    then = time.time() - age
    os.utime(str(path), (then, then))


def test_stale_lock_is_replaced(subject):
    make_lock(subject / "state.lock", 31)
    add_concept(subject, "one")
    assert "one" in store.load(subject)["concepts"]
    assert not (subject / "state.lock").exists()


def test_stale_break_lock_does_not_block_forever(subject):
    make_lock(subject / "state.lock", 31)
    make_lock(subject / "state.lock.break", 31)
    add_concept(subject, "one")
    assert sorted(p.name for p in subject.iterdir()) == ["state.json", "state.json.bak", "tests"]


def test_fresh_lock_is_respected(subject, monkeypatch):
    monkeypatch.setattr(store, "LOCK_WAIT", 0.2)
    make_lock(subject / "state.lock", 0)
    before = state_bytes(subject)
    with pytest.raises(TutorError):
        add_concept(subject, "one")
    assert state_bytes(subject) == before
    assert (subject / "state.lock").read_text(encoding="utf-8") == "someone else"


def test_waits_for_a_lock_to_be_released(subject):
    lock = subject / "state.lock"
    make_lock(lock, 0)
    timer = threading.Timer(0.3, lock.unlink)
    timer.start()
    add_concept(subject, "one")
    timer.join()
    assert "one" in store.load(subject)["concepts"]


def test_lost_lock_saves_nothing(subject):
    before = state_bytes(subject)
    lock = subject / "state.lock"
    with pytest.raises(TutorError):
        with store.edit(subject) as state:
            state["concepts"]["one"] = {}
            lock.write_text("taken over", encoding="utf-8")
    assert state_bytes(subject) == before
    assert lock.read_text(encoding="utf-8") == "taken over"


def test_helpers_work_on_any_json_file(tmp_path):
    path = tmp_path / "points.json"
    store.write_json(path, {"points": []})
    with store.edit_json(path) as data:
        data["points"].append("न")
    assert store.read_json(path) == {"points": ["न"]}
    assert (tmp_path / "points.json.bak").is_file()
    assert not (tmp_path / "points.lock").exists()
    path.write_text("{", encoding="utf-8")
    with pytest.raises(TutorError, match=r"points\.json\.bak"):
        store.read_json(path)


# --- sessions and dates --------------------------------------------------


def test_session_ids(subject):
    for expected in ("2026-12-26-1", "2026-12-26-2"):
        result = run("session", "new", cwd=subject, env={"AI_TUTOR_TODAY": "2026-12-26"})
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)["session"] == expected
    with store.edit(subject) as state:
        assert store.new_session(state, date(2026, 12, 27)) == "2026-12-27-1"
    assert store.load(subject)["sessions"] == ["2026-12-26-1", "2026-12-26-2", "2026-12-27-1"]


def test_session_new_accepts_a_folder(tmp_path, subject):
    result = run("session", "new", "--folder", subject, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["session"] == "%s-1" % date.today().isoformat()


@pytest.mark.parametrize(
    "args,env",
    [
        (["session", "new"], {}),
        (["session", "new"], {"AI_TUTOR_TODAY": "tomorrow"}),
        (["init", "!!!", "--root", "."], {}),
        (["init", "x", "--root", "missing"], {}),
    ],
)
def test_command_errors_go_to_standard_error(tmp_path, args, env):
    result = run(*args, cwd=tmp_path, env=env)
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.strip() and "Traceback" not in result.stderr


# --- sources -------------------------------------------------------------


def test_check_source_returns_the_resolved_path(subject):
    review = subject / "assignments" / "001" / "review.md"
    review.parent.mkdir(parents=True)
    review.write_text("ok", encoding="utf-8")
    assert store.check_source(subject, "assignments/001/review.md") == review.resolve()
    assert store.check_source(subject, "assignments/../assignments/001/review.md") == review


@pytest.mark.parametrize(
    "source",
    [
        "missing.md", "../secret.md", "", ".", "a\0b",
        "tests", "lessons/001-a",
        "state.json", "state.json.bak", "tests/../state.json",
        "lessons/001-a/points.json", "lessons/001-a/points.json.bak",
    ],
)
def test_check_source_refuses(subject, source):
    (subject.parent / "secret.md").write_text("secret", encoding="utf-8")
    lesson = subject / "lessons" / "001-a"
    lesson.mkdir(parents=True)
    for path in (subject / "state.json.bak", lesson / "points.json", lesson / "points.json.bak"):
        path.write_text("{}", encoding="utf-8")
    with pytest.raises(TutorError):
        store.check_source(subject, source)


def test_check_source_accepts_a_submitted_file_with_a_reserved_name(subject):
    """Only the subject's own records are refused, not work that shares a name."""
    folder = subject / "assignments" / "001" / "submission" / "1"
    folder.mkdir(parents=True)
    for name in ("state.json", "points.json"):
        (folder / name).write_text("{}", encoding="utf-8")
        store.check_source(subject, "assignments/001/submission/1/" + name)


def test_check_source_refuses_the_state_file_in_another_case(subject):
    if not (subject / "STATE.JSON").exists():
        pytest.skip("this file system tells the cases apart")
    with pytest.raises(TutorError):
        store.check_source(subject, "STATE.JSON")


def test_check_source_refuses_absolute_paths(subject):
    with pytest.raises(TutorError):
        store.check_source(subject, str(subject / "state.json"))


def test_check_source_refuses_symlinks_that_leave(subject):
    secret = subject.parent / "secret.md"
    secret.write_text("secret", encoding="utf-8")
    symlink(subject / "link.md", secret)
    symlink(subject / "linked-folder", subject.parent)
    for source in ("link.md", "linked-folder/secret.md"):
        with pytest.raises(TutorError):
            store.check_source(subject, source)
