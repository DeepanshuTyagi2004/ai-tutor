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
            "name", "level", "target", "due", "test_ready", "test_wait", "needs",
            "proof",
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


def test_an_emptied_course_clears_its_file(subject):
    begin(subject, "a")
    state = saved(subject)
    state["concepts"] = {}
    (subject / "state.json").write_text(json.dumps(state), encoding="utf-8")
    assert "progress_warning" not in ok(subject, "home")
    assert progress(subject) == {}


def test_an_emptied_course_keeps_someone_elses_file(subject):
    ok(subject, "session", "new")
    path = subject / "course" / "progress.js"
    path.parent.mkdir()
    path.write_bytes(b"// mine\n")
    assert "progress.js" in ok(subject, "home")["progress_warning"]
    assert path.read_bytes() == b"// mine\n"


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


def open_assignments(folder):
    """The open assignments that progress.js lists."""
    text = (folder / "course" / "progress.js").read_text("ascii")
    start = text.index("window.PROGRESS = ") + len("window.PROGRESS = ")
    return json.loads(text[start:-2])["assignments"]


def assign(folder, name, brief, **files):
    home = folder / "assignments" / name
    home.mkdir(parents=True)
    files["brief"] = brief
    for stem, text in files.items():
        (home / (stem + ".md")).write_text(text, encoding="utf-8")
    return home


BRIEF = (
    "# Assignment 001: Rate limit the API\n\n"
    "Level: 2\nVariant: no\nConcepts: a, b\n\n## Objectives\nLevel: 4\n"
)


def test_an_open_assignment_is_listed_by_the_home_command(subject):
    begin(subject, "a", "b")
    before = (subject / "state.json").read_bytes()
    assign(subject, "001-rate-limit", BRIEF, help="2026-12-26: hint: use a window\n")
    assert ok(subject, "home") == {}
    assert open_assignments(subject) == [{
        "title": "Rate limit the API",
        "level": 2,
        "capstone": False,
        "concepts": ["a", "b"],
        "source": "assignments/001-rate-limit/brief.md",
    }]
    assert (subject / "state.json").read_bytes() == before


def test_a_capstone_brief_is_marked_and_has_no_level(subject):
    begin(subject, "a")
    assign(
        subject, "002-all", "\ufeff# Assignment 002: Join them\nCapstone: yes\nConcepts: a\n"
    )
    ok(subject, "home")
    listed = open_assignments(subject)
    assert [(a["title"], a["level"], a["capstone"]) for a in listed] == [
        ("Join them", None, True)
    ]


def test_the_title_is_the_level_1_heading(subject):
    begin(subject, "a")
    assign(subject, "001-late", "## Objectives\n# Assignment 001: Late title\n")
    assign(subject, "002-none", "## Objectives\n### Assignment 002: Too deep\n#Tag\n")
    ok(subject, "home")
    listed = open_assignments(subject)
    assert [(a["title"], a["level"], a["capstone"]) for a in listed] == [
        ("Late title", None, False)
    ]


def test_reviewed_voided_and_unreadable_assignments_are_not_listed(subject):
    begin(subject, "a")
    assign(subject, "001-done", BRIEF, review=REVIEWED)
    assign(subject, "002-void", BRIEF, help="x\nVoided: 2026-12-26, solution explained\n")
    assign(subject, "003-untitled", "Level: 2\nConcepts: a\n")
    assign(subject, "004-empty-title", "# Assignment 004:\nLevel: 2\n")
    assign(subject, "005-binary", "x").joinpath("brief.md").write_bytes(b"\xff\xfe# x")
    (subject / "assignments" / "006-folder" / "brief.md").mkdir(parents=True)
    (subject / "assignments" / "007-no-brief").mkdir()
    (subject / "assignments" / "notes.md").write_text("notes", encoding="utf-8")
    assert "progress_warning" not in ok(subject, "home")
    assert open_assignments(subject) == []


REVIEWED = "## First ratings\n## Final ratings\nRecorded: 2026-12-26-1\n"
HALF = "## First ratings\n## Defence\n"


@pytest.mark.parametrize("reviews, is_open", [
    ({"review.md": HALF}, True),
    ({"review.md": "## Final ratings\nall met\n"}, True),
    ({"review.md": "Recorded: none\n"}, True),
    ({"review.md": REVIEWED}, False),
    ({"review.md": "\ufeff" + REVIEWED.replace("\n", "\r\n")}, False),
    ({"review.md": REVIEWED, "review-2.md": HALF}, True),
    ({"review.md": HALF, "review-2.md": REVIEWED}, False),
    # By number, not by name: 10 is after 9.
    ({"review-9.md": REVIEWED, "review-10.md": HALF}, True),
    ({"review-9.md": HALF, "review-10.md": REVIEWED}, False),
    ({"review-notes.md": REVIEWED}, True),
])
def test_an_assignment_is_open_until_its_latest_review_is_recorded(
    subject, reviews, is_open
):
    begin(subject, "a")
    home = assign(subject, "001-limit", BRIEF)
    for name, text in reviews.items():
        (home / name).write_bytes(text.encode("utf-8"))
    ok(subject, "home")
    assert len(open_assignments(subject)) == is_open


def test_a_voided_assignment_is_never_open(subject):
    begin(subject, "a")
    assign(subject, "001-void", BRIEF, help="Voided: 2026-12-26\n", review=HALF)
    ok(subject, "home")
    assert open_assignments(subject) == []


def test_an_unreadable_review_skips_its_assignment_only(subject):
    begin(subject, "a")
    assign(subject, "001-binary", BRIEF).joinpath("review.md").write_bytes(b"\xff\xfe")
    (assign(subject, "002-folder", BRIEF) / "review.md").mkdir()
    assign(subject, "003-fine", BRIEF)
    assert "progress_warning" not in ok(subject, "home")
    assert [a["source"] for a in open_assignments(subject)] == [
        "assignments/003-fine/brief.md"
    ]


def test_links_out_of_the_subject_are_not_followed(subject, tmp_path):
    begin(subject, "a")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "brief.md").write_text(BRIEF, encoding="utf-8")
    (outside / "help.md").write_text("hint\n", encoding="utf-8")
    home = subject / "assignments"
    home.mkdir(exist_ok=True)
    try:
        (home / "001-folder").symlink_to(outside, target_is_directory=True)
        (home / "002-brief").mkdir()
        (home / "002-brief" / "brief.md").symlink_to(outside / "brief.md")
        assign(subject, "003-help", BRIEF)
        (home / "003-help" / "help.md").symlink_to(outside / "help.md")
    except OSError:
        pytest.skip("symlinks are not allowed here")
    assert "progress_warning" not in ok(subject, "home")
    assert open_assignments(subject) == []


def test_a_subject_without_assignments_lists_none(subject):
    begin(subject, "a")
    shutil.rmtree(str(subject / "assignments"), ignore_errors=True)
    ok(subject, "home")
    assert open_assignments(subject) == []


def test_a_test_that_must_wait_says_so_until_the_next_session(subject):
    session = begin(subject, "a")
    place(subject, session, "a", 2)
    assert progress(subject)["a"]["test_wait"] is False  # practice comes first
    record(subject, session, "a", "assignment", "pass", "work.md", "--level", "3")
    waiting = progress(subject)["a"]
    assert waiting["test_ready"] is True and waiting["test_wait"] is True
    ok(subject, "session", "new")
    waiting = progress(subject)["a"]
    assert waiting["test_ready"] is True and waiting["test_wait"] is False


TABS = 'home.setAttribute("role", "tablist"); draw(window.PROGRESS);'


def write_home(folder, script, page=""):
    (folder / "course").mkdir(exist_ok=True)
    (folder / "course" / "course.js").write_text(script, encoding="utf-8")
    (folder / "index.html").write_text(page, encoding="utf-8")


def test_a_new_session_asks_to_update_a_home_with_earlier_tabs(subject):
    begin(subject, "a")
    write_home(subject, TABS)
    asked = ok(subject, "session", "new")["course_home"]
    assert "course-home.md" in asked and "test_wait" in asked
    assert "course_home" not in ok(subject, "status")  # once per conversation
    write_home(subject, TABS + " if (c.test_wait) say();")
    assert "course_home" not in ok(subject, "session", "new")


def test_tabs_drawn_in_index_html_are_found_too(subject):
    begin(subject, "a")
    write_home(subject, "draw(window.PROGRESS);", '<div role="tablist"></div>')
    assert "course_home" in ok(subject, "session", "new")


@pytest.mark.parametrize("script", [None, "draw(window.COURSE);", b"\xff\xfe tablist"])
def test_other_homes_are_left_alone(subject, script):
    # No pages, the look of 0.3.5 (it has its own offer), or unreadable.
    begin(subject, "a")
    if isinstance(script, bytes):
        write_home(subject, "")
        (subject / "course" / "course.js").write_bytes(script)
    elif script:
        write_home(subject, script)
    assert "course_home" not in ok(subject, "session", "new")
