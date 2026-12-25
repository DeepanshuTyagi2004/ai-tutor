import json
import os
import re
from pathlib import Path

import pytest

from test_promotion import run, subject  # also puts the scripts folder on sys.path
from ai_tutor import specialist

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "specialists"
FORMAT = ROOT / "skills" / "tutor" / "references" / "specialist-format.md"


def valid():
    return (FIXTURES / "valid.md").read_text(encoding="utf-8")


def change(old, new, text=None):
    text = valid() if text is None else text
    assert old in text
    return text.replace(old, new)


def section(name, text=None):
    """The whole `## name` section, up to the next one."""
    text = valid() if text is None else text
    return re.search(r"^## %s\n.*?(?=^## |\Z)" % name, text, re.M | re.S).group(0)


def problems(text):
    return "\n".join(specialist.check(text))


def test_valid_file_has_no_problems():
    assert specialist.check(valid()) == []


@pytest.mark.parametrize(
    "text",
    [
        valid().replace("\n", "\r\n"),
        "\ufeff" + valid(),
        valid().replace("## ", "##   ").replace("\n\n", "\n\n\n"),
        valid().replace("sourced: yes", "sourced:   Yes  "),
        valid().replace("| none            |", "| -               |"),
        valid().replace("## Levels", "## levels ##"),
        valid().replace("Use no real", "```\n## Not a heading\n```\nUse no real"),
    ],
    ids=["crlf", "bom", "spacing", "case", "dash", "closing", "fence"],
)
def test_harmless_variation_is_accepted(text):
    assert specialist.check(text) == []


def test_comment_marker_in_content_does_not_hide_later_sections():
    text = change('"A timeout means', '`<!--` opens a comment. "A timeout means')
    assert specialist.check(text) == []


def test_long_heading_is_checked_quickly():
    text = change("## Changes", "## x%sx\n\n## Changes" % (" " * 200000))
    assert "not a specialist section" in problems(text)


def test_reports_missing_empty_and_misordered_sections():
    assert "Add the section `## Safety notes`" in problems(
        change(section("Safety notes"), "")
    )
    for empty in ("", "\n<!-- todo -->\n", "\n### Later\n\n- \n", "\nTODO\n"):
        text = change(section("Safety notes"), "## Safety notes\n%s\n" % empty)
        assert "`## Safety notes` is empty" in problems(text)
    levels = section("Levels")
    moved = change("## Changes", levels + "## Changes", change(levels, ""))
    assert "`## Levels`" in problems(moved) and "order" in problems(moved)
    twice = change("## Changes", section("Scope") + "## Changes")
    assert "`## Scope` appears twice" in problems(twice)
    extra = change("## Changes", "## Rules\n\nText.\n\n## Changes")
    assert "`## Rules`" in problems(extra)
    assert "not closed" in problems(change("## Changes", "```\n## Changes"))


@pytest.mark.parametrize(
    "old,new,expected",
    [
        ("---\narea", "area", "front matter"),
        ("area: valid\n", "", "`area:`"),
        ("version: 1\n", "", "`version:`"),
        ("version: 1", "version: 1.5", "whole number"),
        ("version: 1", "version: 0", "whole number"),
        ("sourced: yes", "sourced: maybe", "`yes` or `no`"),
    ],
)
def test_reports_bad_front_matter(old, new, expected):
    assert expected in problems(change(old, new))


def test_area_must_match_when_given():
    assert specialist.check(valid(), area="valid") == []
    assert "http" in "\n".join(specialist.check(valid(), area="http"))


def test_reports_prerequisite_loop_and_unknown_id():
    found = problems((FIXTURES / "broken.md").read_text(encoding="utf-8"))
    assert "a -> b -> a" in found
    assert "'ghost'" in found


@pytest.mark.parametrize(
    "old,new,expected",
    [
        ("| id ", "| name ", "columns"),
        ("`api-design`    |", "`http-basics`   |", "twice"),
        ("`api-design`    |", "`api design`    |", "one word"),
        ("`api-design`    |", "                |", "no id"),
        ("Inputs, outputs and errors per call ", "", "no meaning"),
        ("| http-basics     |", "|", "cells"),
        ("| none            |", "| http-basics     |", "requires itself"),
    ],
)
def test_reports_bad_concept_table(old, new, expected):
    assert expected in problems(change(old, new))


def test_concept_table_needs_a_row():
    text = change(
        section("Concepts"),
        "## Concepts\n\n| id | meaning | requires |\n|---|---|---|\n\n",
    )
    assert "at least one concept" in problems(text)


def test_sourced_file_needs_a_link_and_a_date():
    no_link = change("https://www.rfc-editor.org/rfc/rfc9110", "RFC 9110")
    assert "link" in problems(no_link)
    for date in ("Opened recently.", "Opened 2026-13-45."):
        assert "date" in problems(change("Opened 2026-12-25.", date))
    # A date inside the link is not the date it was opened.
    in_url = change("rfc9110 -", "2020-01-01 -", change("Opened 2026-12-25.", ""))
    assert "date" in problems(in_url)
    second = change("## Changes", "- https://example.com - more.\n\n## Changes")
    assert "example.com" in problems(second)
    wrapped = change(" - method", " -\n  method")
    assert specialist.check(change(". Opened", ".\n  Opened", wrapped)) == []


def test_unsourced_file_is_allowed_but_must_say_so():
    text = change("sourced: yes", "sourced: no")
    assert "Unsourced" in problems(text)
    text = change(
        section("Sources", text),
        "## Sources\n\nUnsourced: written without web access.\n\n",
        text,
    )
    assert specialist.check(text) == []


def test_version_above_1_needs_a_changes_entry():
    text = change("version: 1\nsourced", "version: 2\nsourced")
    assert "version 2" in problems(text)
    assert "version 2" in problems(text + "- version 2:\n")
    assert "version 2" in problems(text + "- version 20: more retries.\n")
    for entry in ("- version 2: added retries.", "- **v2** - added retries.",
                  "| version 2 | added retries |"):
        assert specialist.check(text + entry + "\n") == []


def test_format_file_examples_make_a_valid_specialist():
    text = FORMAT.read_text(encoding="utf-8")
    examples = re.findall(r"^```markdown\n(.*?)^```$", text, re.M | re.S)
    built = "\n".join(examples)
    assert re.findall(r"^## (.+)$", built, re.M) == list(specialist.SECTIONS)
    assert specialist.check(built) == []
    assert "nothing personal" in text


# --- command --------------------------------------------------------------


def save(folder, name, text):
    path = folder / "specialists" / name
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def check(folder, area):
    return run(folder, "specialist", "check", area)


def refused(result):
    assert result.returncode != 0 and result.stdout == ""
    assert result.stderr.startswith("Error: ") and "Traceback" not in result.stderr
    return result.stderr


def test_command_reports_and_exits_0(subject):
    save(subject, "valid.md", valid())
    save(subject, "broken.md", (FIXTURES / "broken.md").read_text(encoding="utf-8"))
    result = check(subject, "valid")
    assert result.returncode == 0
    assert json.loads(result.stdout) == {"area": "valid", "valid": True, "problems": []}
    result = check(subject, "broken")
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["valid"] is False and report["problems"]


def test_command_needs_the_file_and_the_matching_area(subject):
    assert "does not exist" in refused(check(subject, "missing"))
    save(subject, "other.md", valid())
    assert "other" in json.loads(check(subject, "other").stdout)["problems"][0]
    save(subject, "latin.md", "x").write_bytes(b"\xff\xfe\x00")
    assert "UTF-8" in refused(check(subject, "latin"))


@pytest.mark.parametrize(
    "area", ["../valid", "a/b", "a\\b", "..", ".", "valid.md", "Valid", ""]
)
def test_command_refuses_names_that_are_not_plain(subject, area):
    save(subject, "valid.md", valid())
    (subject / "valid.md").write_text(valid(), encoding="utf-8")
    refused(check(subject, area))


@pytest.mark.skipif(not hasattr(os, "symlink") or os.name == "nt", reason="symlinks")
@pytest.mark.parametrize("escape", ["file", "folder", "inside-subject", "loop"])
def test_command_refuses_symlinks_that_leave(subject, tmp_path, escape):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "valid.md").write_text(valid(), encoding="utf-8")
    if escape == "folder":
        (subject / "specialists").symlink_to(outside)
    else:
        (subject / "specialists").mkdir()
        link = subject / "specialists" / "valid.md"
        if escape == "inside-subject":
            (subject / "valid.md").write_text(valid(), encoding="utf-8")
        link.symlink_to(
            {"file": outside / "valid.md",
             "inside-subject": subject / "valid.md",
             "loop": link}[escape]
        )
    refused(check(subject, "valid"))


# --- damaged state.json ---------------------------------------------------


@pytest.mark.parametrize(
    "damage,command",
    [
        ({"sessions": [5]}, ("session", "new")),
        ({"evidence": [{}]}, ("concept", "add", "x", "--name", "X",
                              "--specialist", "s", "--requires", "y")),
        ({"concepts": {"x": []}}, ("concept", "set-target", "x", "2")),
    ],
)
def test_damaged_state_gives_a_clean_error(subject, damage, command):
    path = subject / "state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    state.update(damage)
    if "evidence" in damage:
        state["concepts"] = {"y": None}
        command = ("evidence", "add", "y", "--kind", "recall", "--result", "pass",
                   "--source", "state.json", "--session", "s")
        state["sessions"] = ["s"]
    path.write_text(json.dumps(state), encoding="utf-8")
    before = path.read_bytes()
    error = refused(run(subject, *command))
    assert re.search(r"\w+Error: ", error[len("Error: "):])  # type and message kept
    assert "validate" in error
    assert path.read_bytes() == before
