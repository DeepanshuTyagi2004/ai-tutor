import json
import os
import shutil

import pytest
from test_promotion import fails, ok, subject  # noqa: F401  (subject is a fixture)
from test_roadmap import roadmap, specialist

import tutor
from ai_tutor import course, rules


def progress(folder):
    """The data of course/progress.js, with its shape checked."""
    first, rest = (folder / "course" / "progress.js").read_text("ascii").split("\n", 1)
    assert first == course.MARK
    start, end = "window.PROGRESS = ", ";\n"
    assert rest.startswith(start) and rest.endswith(end)
    return json.loads(rest[len(start):-len(end)])["concepts"]


def saved(folder):
    return json.loads((folder / "state.json").read_text("utf-8"))


def add_concept(folder, id, *more):
    return ok(folder, "concept", "add", id, "--name", id.upper(), "--specialist", "sd", *more)


def begin(folder, *ids):
    session = ok(folder, "session", "new")["session"]
    for id in ids:
        add_concept(folder, id)
    return session


def place(folder, session, id, level, source="review.md"):
    return ok(
        folder, "place", id, str(level), "--source", source, "--session", session
    )


def record(folder, session, id, kind, result, source, *more):
    (folder / source).write_text("work", encoding="utf-8")
    return ok(
        folder, "evidence", "add", id, "--kind", kind, "--result", result,
        "--source", source, "--session", session, *more
    )


def test_nothing_is_written_without_concepts(subject):
    assert "progress_warning" not in ok(subject, "session", "new")
    assert not (subject / "course").exists()


def test_levels_targets_and_dates_match_the_state(subject):
    session = begin(subject, "a", "b")
    place(subject, session, "a", 2)
    ok(subject, "session", "new")
    written, state = progress(subject), saved(subject)["concepts"]
    status = ok(subject, "status")["concepts"]
    assert set(written) == {"a", "b"}
    for id, item in written.items():
        assert set(item) == {
            "name", "level", "target", "due", "test_ready", "needs", "proof"
        }
        for field in ("name", "level", "target", "due"):
            assert item[field] == state[id][field]
        assert item["test_ready"] is status[id]["test_ready"]
    assert written["a"]["level"] == 2 and written["a"]["due"]
    assert {written["a"]["test_ready"], written["b"]["test_ready"]} == {True, False}


def test_a_locked_concept_names_what_it_needs(subject):
    begin(subject, "a")
    add_concept(subject, "b", "--requires", "a")
    assert progress(subject)["b"]["needs"] == [{"id": "a", "level": 2}]
    assert progress(subject)["a"]["needs"] == []
    ok(subject, "concept", "set-target", "a", "1")
    assert progress(subject)["b"]["needs"] == [{"id": "a", "level": 1}]


@pytest.mark.parametrize("opened", ["met", "evidence", "at target"])
def test_an_open_concept_needs_nothing(subject, opened):
    session = begin(subject, "a")
    add_concept(subject, "b", "--requires", "a", "--target", "1")
    if opened == "met":
        place(subject, session, "a", 2)
    elif opened == "evidence":
        record(subject, session, "b", "recall", "fail", "answer.md")
    else:
        place(subject, session, "b", 1)
    assert progress(subject)["b"]["needs"] == []


def test_proof_holds_passes_only(subject, monkeypatch):
    session = begin(subject, "a", "b", "c")
    place(subject, session, "b", 0)
    place(subject, session, "c", 2)
    record(subject, session, "a", "exercise", "fail", "bad.md")
    record(subject, session, "a", "test", "pass", "test.md", "--level", "1")
    record(subject, session, "a", "exercise", "pass", "good.md", "--assisted")

    monkeypatch.setenv("AI_TUTOR_TODAY", "2027-01-10")
    later = ok(subject, "session", "new")["session"]
    ok(
        subject, "review", "c", "--result", "pass", "--source", "review.md",
        "--session", later,
    )

    written = progress(subject)
    day = "2026-12-26"
    assert written["a"]["proof"] == [
        {"kind": "test", "level": 1, "assisted": False, "date": day,
         "source": "test.md"},
        {"kind": "exercise", "level": None, "assisted": True, "date": day,
         "source": "good.md"},
    ]
    assert written["b"]["proof"] == []
    assert written["c"]["proof"] == [
        {"kind": "diagnostic", "level": 2, "assisted": False, "date": day,
         "source": "review.md"},
        {"kind": "review", "level": None, "assisted": False, "date": "2027-01-10",
         "source": "review.md"},
    ]


def test_an_unchanged_file_is_not_written_again(subject):
    begin(subject, "a")
    path = subject / "course" / "progress.js"
    os.utime(str(path), ns=(0, 0))
    ok(subject, "misconception", "add", "a", "thinks a cache never expires")
    assert path.stat().st_mtime_ns == 0


def test_reading_commands_write_nothing(subject):
    begin(subject, "a")
    (subject / "course" / "progress.js").unlink()
    ok(subject, "status")
    ok(subject, "validate")
    assert not (subject / "course" / "progress.js").exists()


def test_a_refused_command_writes_nothing(subject):
    session = begin(subject, "a")
    (subject / "course" / "progress.js").unlink()
    fails(subject, "promote", "a", "--session", session)
    assert not (subject / "course" / "progress.js").exists()


def test_a_failed_write_keeps_the_evidence(subject):
    session = begin(subject, "a")
    shutil.rmtree(str(subject / "course"))
    (subject / "course").write_text("not a folder", encoding="utf-8")
    result = record(subject, session, "a", "recall", "pass", "answer.md")
    assert "progress.js" in result["progress_warning"]
    assert [e["source"] for e in saved(subject)["evidence"]] == ["answer.md"]


def test_an_unforeseen_error_is_only_a_warning(subject, monkeypatch, capsys):
    session = begin(subject, "a")
    (subject / "answer.md").write_text("work", encoding="utf-8")

    def broken(state):
        raise KeyError("surprise")

    monkeypatch.setattr(rules, "course_progress", broken)
    code = tutor.main([
        "evidence", "add", "a", "--kind", "recall", "--result", "pass",
        "--source", "answer.md", "--session", session, "--folder", str(subject),
    ])
    assert code == 0
    warning = json.loads(capsys.readouterr().out)["progress_warning"]
    assert "progress.js" in warning and "KeyError" in warning
    assert [e["source"] for e in saved(subject)["evidence"]] == ["answer.md"]


def test_promote_and_roadmap_apply_update_the_file(subject):
    session = begin(subject, "a")
    record(subject, session, "a", "test", "pass", "test.md", "--level", "1")
    ok(subject, "promote", "a", "--session", session)
    assert progress(subject)["a"]["level"] == 1

    specialist(subject, "web", [("b", "none")])
    roadmap(subject, "1. `b` - the next one\n")
    ok(subject, "roadmap", "apply", "--session", session)
    assert "b" in progress(subject)


def test_someone_elses_file_is_kept(subject):
    begin(subject, "a")
    path = subject / "course" / "progress.js"
    path.write_bytes(b"// mine\nwindow.PROGRESS = 1;\n")
    result = add_concept(subject, "b")
    assert "progress.js" in result["progress_warning"]
    assert path.read_bytes() == b"// mine\nwindow.PROGRESS = 1;\n"
    assert "b" in saved(subject)["concepts"]


def test_a_linked_course_folder_is_not_followed(subject, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        (subject / "course").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks are not allowed here")
    ok(subject, "session", "new")
    result = add_concept(subject, "a")
    assert "progress.js" in result["progress_warning"]
    assert list(outside.iterdir()) == []


def test_a_damaged_concept_does_not_stop_the_rest(subject):
    begin(subject, "a", "broken")
    add_concept(subject, "b", "--requires", "broken")
    state = saved(subject)
    state["concepts"]["broken"]["level"] = "two"
    state["concepts"]["gone"] = None
    state["evidence"].append("junk")
    (subject / "state.json").write_text(json.dumps(state), encoding="utf-8")
    assert course.update(subject) is None
    written = progress(subject)
    assert set(written) == {"a", "b"}
    assert written["b"]["needs"] == [{"id": "broken", "level": 2}]


def test_the_file_is_plain_ascii(subject):
    begin(subject, "a")
    state = saved(subject)
    state["concepts"]["a"]["name"] = "Cach\u00e9 </script>"
    (subject / "state.json").write_text(json.dumps(state), encoding="utf-8")
    assert course.update(subject) is None
    content = (subject / "course" / "progress.js").read_bytes()
    content.decode("ascii")
    assert b"</script" not in content
    assert progress(subject)["a"]["name"] == "Cach\u00e9 </script>"
