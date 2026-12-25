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
        ("`api-design`    |", "`api design`    |", "single hyphens"),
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
    filled = {
        "area": "sample", "yes or no": "yes", "first-concept": "basics",
        "next-concept": "practice", "1 to 4": "1",
        "https link": "https://example.com/page", "YYYY-MM-DD": "2026-12-25",
    }
    built = re.sub(r"<([^<>\n]+)>", lambda m: filled.get(m[1], "filled text"), built)
    assert re.findall(r"^## (.+)$", built, re.M) == list(specialist.SECTIONS)
    assert specialist.check(built, area="sample") == []
    assert "nothing personal" in text


def format_blocks():
    text = FORMAT.read_text(encoding="utf-8")
    return re.findall(r"^```markdown\n(.*?)^```$", text, re.M | re.S)


def test_placeholders_equal_those_of_the_format_file():
    found = re.findall(r"<[^<>\n]+>", "".join(format_blocks()[1:]))
    assert set(specialist.PLACEHOLDERS) == set(found) | {"<why>"}
    assert "`- Unsourced: <why>`" in FORMAT.read_text(encoding="utf-8")


@pytest.mark.parametrize("name", specialist.SECTIONS)
def test_a_placeholder_left_in_a_section_is_reported(name):
    example = "".join(format_blocks()[1:])
    own = re.findall(r"<[^<>\n]+>", section(name, example))
    blank = (own or specialist.PLACEHOLDERS)[0]
    old = section(name)
    text = change(old, old.rstrip() + "\n\n- %s\n\n" % blank)
    assert "Replace the placeholder `%s` in `## %s`." % (blank, name) in problems(text)


def test_unfilled_format_is_refused():
    assert "Replace the placeholder" in problems("".join(format_blocks()))


def test_real_text_with_angle_brackets_is_accepted():
    real = 'Use `List<T>`, `<div class="a">`, <br/>, `<area>` and 1 < n > 0.\n'
    assert specialist.check(change("Use no real", real + "Use no real")) == []


def test_unsourced_line_of_the_format_is_accepted():
    text = change(section("Sources"), "## Sources\n\n- Unsourced: no web access.\n\n",
                  change("sourced: yes", "sourced: no"))
    assert specialist.check(text) == []
    left = change("no web access.", "<why>", text)
    assert "`<why>`" in problems(left)


# --- review fixes ---------------------------------------------------------


@pytest.mark.parametrize(
    "after",
    [
        "### Notes\n\n| topic | note |\n|---|---|\n| retries | later |",
        "### Notes\n\n| a | b | c |\n|---|---|---|\n| x | y | z |",
        "| topic | note |\n|---|---|\n| retries | later |",
        "| a | b | c |\n|---|---|---|\n| x | y | z |",
        "#### Why\n\nRetries | timeouts come last.",
    ],
)
def test_other_tables_under_concepts_are_not_concepts(after):
    text = change("## Levels", after + "\n\n## Levels")
    assert specialist.check(text) == []


@pytest.mark.parametrize("gap", ["\n### More\n\n", "\n"])
def test_a_second_concept_table_is_reported(gap):
    more = gap + "| id | meaning | requires |\n|---|---|---|\n| x | X | x |\n\n"
    assert "one table" in problems(change("## Levels", more + "## Levels"))


def with_levels(body):
    return change(section("Levels"), "## Levels\n\n%s\n\n" % body)


@pytest.mark.parametrize(
    "form",
    [
        "- {n}: does it.",
        "- Level {n}: does it.",
        "- **Level {n}**: does it.",
        "- **Level {n}:** does it.",
        "**Level {n}** - does it.",
        "Level {n}: does it.",
        "{n}. does it.",
        "### Level {n}\n\nDoes it.",
        "### Level {n}\n\n1. names it\n2. uses it",
        "### Level {n}: Title\n\nDoes it.",
        "- Level {n}:\n  - does it.",
        "| {n} | does it |",
        "| Level {n} | does it |",
    ],
)
def test_levels_accepts_reasonable_forms(form):
    body = "\n".join(form.format(n=n) for n in range(1, 5))
    assert specialist.check(with_levels(body)) == []


@pytest.mark.parametrize(
    "body",
    [
        "\n".join("- Level %d (recall): does it." % n for n in range(1, 5)),
        "\n".join("- %d (recall): does it." % n for n in range(1, 5)),
        "\n".join("- Level %d Recall: does it." % n for n in range(1, 5)),
        "\n".join("- **Level %d (recall):** does it." % n for n in range(1, 5)),
        "- Level 1: a\n- 2: b\n- Level 3: c\n- 4: d",
        "- Level 1 (recall): a\n- 2 (apply): b\n- **3:** c\n- 4 - d",
    ],
)
def test_levels_accepts_glosses_and_mixed_labels(body):
    assert specialist.check(with_levels(body)) == []


@pytest.mark.parametrize(
    "body,missing",
    [
        ("- Level 1 (recall):\n- Level 2 Apply:\n- 3 (alone):\n- Level 4: d",
         "1, 2, 3"),
        ("- Level 1 and 2 learners struggle.\n- Level 3: c\n- Level 4: d", "1, 2"),
        ("Level 1: a\n2. a list item\n3. another\n4. last", "2, 3, 4"),
        ("- Level 1: a\n  - 2: nested\n  - 3: nested\n  - 4: nested", "2, 3, 4"),
    ],
)
def test_levels_still_reports_missing_ones_with_glosses(body, missing):
    found = specialist.check(with_levels(body))
    assert len(found) == 1 and found[0].endswith("Missing: %s." % missing), found


@pytest.mark.parametrize(
    "body,missing",
    [
        ("- 1: recalls.\n- 2: applies.", "3, 4"),
        ("Learners get better over time.", "1, 2, 3, 4"),
        ("- 1: a\n- 2:\n- 3: c\n- 4: TODO", "2, 4"),
        ("| 1 | a |\n| 2 |  |\n| 3 | c |\n| 4 | d |", "2"),
        ("### Level 1\n\n1. a\n2. b\n3. c\n4. d", "2, 3, 4"),
        ("### Level 1\n\na\n\n### Level 2\n\n### Level 3\n\nc\n\n"
         "### Level 4\n\n### Notes\n\nMore.", "2, 4"),
        ("- 1: a\n- 2: b\n- 3: c\n<!-- - 4: d -->", "4"),
        ("### Level 1: Recall\n\n### Level 2\n\nb\n\n### Level 3\n\nc\n\n"
         "### Level 4\n\nd", "1"),
    ],
)
def test_levels_reports_the_missing_ones(body, missing):
    found = specialist.check(with_levels(body))
    assert len(found) == 1 and found[0].endswith("Missing: %s." % missing), found


@pytest.mark.parametrize(
    "line",
    ["```curl -v``` shows the headers.", "```a``` and ```b```"],
)
def test_inline_triple_backticks_do_not_open_a_fence(line):
    text = change("Use no real", line + "\nUse no real")
    assert specialist.check(text) == []
    only = change(section("Safety notes"), "## Safety notes\n\n%s\n\n" % line)
    assert specialist.check(only) == []


@pytest.mark.parametrize(
    "entry,accepted",
    [
        ("- version 2. Added retries.", True),
        ("### Version 2\n\n- added retries", True),
        ("### Version 2 (2026-12-25)\n\nAdded retries.", True),
        ("- version 2:\n  - added retries", True),
        ("- version 20. Added retries.", False),
        ("- version 2.1. Added retries.", False),
        ("### Version 20\n\n- added retries", False),
        ("### Version 2.1\n\n- added retries", False),
        ("### Version 2\n\n### Version 1\n\n- first", False),
        ("- version 2.", False),
        ("### Version 2\n\n#### Why\n\nRetries were missing.", True),
        ("### Version 2\n#### Why\nRetries were missing.", True),
        ("### Version 2\n\n#### Added\n\n- retries", True),
        ("### Version 2\n\n#### Added\n\n### Version 1\n\n- first", False),
        ("### Version 2\n\n#### Added", False),
    ],
)
def test_changes_entry_forms(entry, accepted):
    text = change("version: 1\nsourced", "version: 2\nsourced") + "\n" + entry + "\n"
    assert (specialist.check(text) == []) == accepted


def with_sources(body):
    return change(section("Sources"), "## Sources\n\n%s\n\n" % body)


@pytest.mark.parametrize(
    "body",
    [
        "- https://example.com/a\n  - Opened 2026-12-25.",
        "- https://example.com/a\n\n  Opened 2026-12-25.",
        "- Opened 2026-12-25:\n  - https://example.com/a",
        "1. https://example.com/a\n   * Why: codes.\n   * Opened 2026-12-25.",
    ],
)
def test_date_below_its_link_counts(body):
    assert specialist.check(with_sources(body)) == []


@pytest.mark.parametrize(
    "body",
    [
        "- https://example.com/a 2026-12-25\n  - https://example.com/b",
        "- https://example.com/b\n- Opened 2026-12-25.",
        "  - https://example.com/b\n  - Opened 2026-12-25.",
    ],
)
def test_a_date_elsewhere_does_not_count(body):
    assert "example.com/b" in problems(with_sources(body))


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
                   "--source", "note.md", "--session", "s")
        (subject / "note.md").write_text("x", encoding="utf-8")
        state["sessions"] = ["s"]
    path.write_text(json.dumps(state), encoding="utf-8")
    before = path.read_bytes()
    error = refused(run(subject, *command))
    assert re.search(r"\w+Error: ", error[len("Error: "):])  # type and message kept
    assert "validate" in error
    assert path.read_bytes() == before
