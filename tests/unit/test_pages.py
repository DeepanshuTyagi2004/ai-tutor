import base64
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "tutor" / "scripts"
SCRIPT = SCRIPTS / "tutor.py"
TEMPLATE = SCRIPTS.parent / "assets" / "page-template.html"
sys.path.insert(0, str(SCRIPTS))

from ai_tutor import pages, store  # noqa: E402
from ai_tutor.store import TutorError  # noqa: E402

LESSON = "003-caching"
CONTENT = (
    "<h1>Caching</h1>\n"
    '<section data-section="write-through"><p>The cache is updated first.</p></section>\n'
    '<div data-question="q2"><p>Which TTL?</p></div>\n'
)
HEADER = "[AI Tutor points] subject: system-design | lesson: 003-caching | page version: 1"
BLOCK = """%s

1. DOUBT (id: p-7f3a91bc) | section: write-through
   Quote: "the cache is updated first"
   What happens if the database write fails?

2. ANSWER (id: p-91bc04de) | question: q2
   I would use a TTL.

3. FOLLOW-UP (id: p-08d2e4aa) | reply to: p-7f3a91bc
   And if the retry fails too?

[end of points: 3]
""" % HEADER


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_TUTOR_CONFIG", str(tmp_path / "config" / "config.json"))
    monkeypatch.delenv("AI_TUTOR_TODAY", raising=False)


@pytest.fixture
def subject(tmp_path):
    root = tmp_path / "learning"
    root.mkdir()
    folder = store.init_subject(root, "System Design")
    lesson(folder, LESSON, CONTENT)
    return folder


def lesson(folder, name, content):
    path = folder / "lessons" / name
    path.mkdir(parents=True, exist_ok=True)
    (path / "content.html").write_text(content, encoding="utf-8")
    return path


def saved(folder):
    path = folder / "lessons" / LESSON / "points.json"
    return json.loads(path.read_text(encoding="utf-8"))


def block(*points, header=HEADER, end=True):
    text = header + "\n\n" + "\n\n".join(points) + "\n"
    if end:
        text += "\n[end of points: %d]\n" % len(points)
    return text


def doubt(number, ident, *lines):
    head = "%d. DOUBT (id: %s) | section: write-through" % (number, ident)
    return "\n".join([head] + ["   " + line for line in lines])


def test_parses_all_three_types():
    header, points, problems = pages.parse_points(BLOCK)
    assert header == {"subject": "system-design", "lesson": LESSON, "version": 1}
    assert problems == []
    assert points == [
        {
            "id": "p-7f3a91bc", "type": "doubt", "target": "write-through",
            "quote": "the cache is updated first",
            "text": "What happens if the database write fails?",
        },
        {"id": "p-91bc04de", "type": "answer", "target": "q2", "quote": "",
         "text": "I would use a TTL."},
        {"id": "p-08d2e4aa", "type": "followup", "target": "p-7f3a91bc", "quote": "",
         "text": "And if the retry fails too?"},
    ]


def test_same_block_twice_adds_nothing(subject):
    first = pages.add_points(subject, BLOCK)
    assert first["added"] == ["p-7f3a91bc", "p-91bc04de", "p-08d2e4aa"]
    before = saved(subject)
    second = pages.add_points(subject, BLOCK)
    assert second["added"] == []
    assert second["existing"] == first["added"]
    assert second["problems"] == []
    assert saved(subject) == before


def test_same_id_with_other_text_keeps_saved_text_and_reply(subject):
    pages.add_points(subject, BLOCK)
    pages.answer(subject, LESSON, "p-7f3a91bc", "It is retried.")
    result = pages.add_points(subject, block(doubt(1, "p-7f3a91bc", "Changed text")))
    assert result["added"] == [] and result["existing"] == ["p-7f3a91bc"]
    assert "p-7f3a91bc" in result["problems"][0]
    point = saved(subject)["points"][0]
    assert point["text"] == "What happens if the database write fails?"
    assert point["reply"] == "It is retried."


def test_text_with_code_and_numbered_list_survives():
    lines = [
        "Is this right?",
        "",
        "1. write the database",
        "2. DOUBT (id: p-00000000) | section: fake",
        "```python",
        "    cache.set(key, value)",
        "```",
        "[end of points: 9]",
        "गणित ✓",
    ]
    _, points, problems = pages.parse_points(block(doubt(1, "p-11111111", *lines)))
    assert problems == []
    assert [p["text"] for p in points] == ["\n".join(lines)]


def test_windows_line_endings():
    expected = pages.parse_points(BLOCK)
    assert pages.parse_points(BLOCK.replace("\n", "\r\n")) == expected
    assert pages.parse_points("\ufeff" + BLOCK.replace("\n", "\r")) == expected


@pytest.mark.parametrize(
    "wrapped",
    [
        "Here are my points, thanks!\n\n" + BLOCK + "\nPlease answer the first one.\n",
        "```text\n" + BLOCK + "```\n",
        "".join("> " + line + "\n" for line in BLOCK.splitlines()),
        "".join("    " + line + "\n" for line in BLOCK.splitlines()),
        # A chat box that drops trailing spaces leaves blank lines empty.
        "\n".join(line.rstrip() for line in BLOCK.splitlines()),
    ],
)
def test_chat_text_and_fences_around_the_block(wrapped):
    assert pages.parse_points(wrapped) == pages.parse_points(BLOCK)


def test_non_breaking_spaces_as_indentation_only():
    text = block(doubt(1, "p-11111111", "\xa0kept")).replace("\n   ", "\n\xa0\xa0\xa0")
    _, points, problems = pages.parse_points(text)
    assert problems == [] and points[0]["text"] == "\xa0kept"


def test_only_a_leading_byte_order_mark_is_dropped(subject):
    written = "\ufeffa\ufeffb\ufeff"
    text = "\ufeff" + block(doubt(1, "p-11111111", written))
    _, points, problems = pages.parse_points(text)
    assert problems == [] and points[0]["text"] == written
    pages.add_points(subject, text)
    pages.answer(subject, LESSON, "p-11111111", "\ufeffx\ufeffy")
    assert saved(subject)["points"][0]["reply"] == "x\ufeffy"


@pytest.mark.parametrize("space", [" ", "  \t", "\xa0"])
def test_space_after_the_quote_line_is_ignored(space):
    spoiled = BLOCK.replace('is updated first"', 'is updated first"' + space)
    assert pages.parse_points(spoiled) == pages.parse_points(BLOCK)


def refusal(subject, content):
    lesson(subject, LESSON, content)
    with pytest.raises(TutorError) as caught:
        pages.build(subject, LESSON)
    return str(caught.value)


@pytest.mark.parametrize(
    "tag",
    ["<a href=/q?x=1>y</a>", "<p data-x=a=b>y</p>", "<a title=t href=/q?x=1>y</a>"],
)
def test_unquoted_value_with_equals_is_explained(subject, tag):
    message = refusal(subject, tag)
    assert "quotes" in message and "&lt;" not in message


def test_each_problem_is_listed_once(subject):
    message = refusal(subject, "<p onclick=a onclick=b>x</p>\n<p onclick=c>y</p>\n")
    assert message.count("the onclick event handler on <p>") == 1
    assert "lines 1, 2:" in message


@pytest.mark.parametrize(
    "tail",
    [
        "   And if the ret",
        "   And if the retry\nsorry, sent too early",
        "   And if the retry\n```",
    ],
)
def test_cut_off_block_saves_complete_points_and_reports_problem(subject, tail):
    text = BLOCK.split("   And if the retry")[0] + tail
    result = pages.add_points(subject, text)
    assert result["added"] == ["p-7f3a91bc", "p-91bc04de"]
    assert result["problems"]
    # The complete block can be pasted afterwards: nothing partial was kept.
    again = pages.add_points(subject, BLOCK)
    assert again["added"] == ["p-08d2e4aa"] and again["problems"] == []


def test_cut_inside_the_next_heading_keeps_the_point_before_it():
    text = BLOCK.split("LOW-UP")[0]
    _, points, problems = pages.parse_points(text)
    assert [p["id"] for p in points] == ["p-7f3a91bc", "p-91bc04de"]
    assert problems


def test_damaged_points_are_reported_and_the_rest_are_saved():
    text = block(
        doubt(1, "p-11111111", "good"),
        "2. DOUBT (id: nonsense) | section: write-through\n   bad id",
        doubt(3, "p-33333333", "lost the", "") + "\nindentation here",
        doubt(4, "p-44444444"),
        doubt(5, "p-55555555", "also good"),
    )
    _, points, problems = pages.parse_points(text)
    assert [p["id"] for p in points] == ["p-11111111", "p-55555555"]
    assert len(problems) == 3


def test_missing_point_and_second_block_are_reported():
    text = block(doubt(1, "p-11111111", "x")).replace("points: 1]", "points: 2]")
    assert pages.parse_points(text)[2]
    two = BLOCK + "\n" + BLOCK
    _, points, problems = pages.parse_points(two)
    assert len(points) == 3 and problems


def test_no_block_is_refused(subject):
    with pytest.raises(TutorError, match="AI Tutor points"):
        pages.add_points(subject, "What is a cache?")


@pytest.mark.parametrize(
    "old, new",
    [
        ("subject: system-design", "subject: python"),
        ("lesson: 003-caching", "lesson: 004-missing"),
        ("lesson: 003-caching", "lesson: ../x"),
        ("lesson: 003-caching", "lesson: .."),
        ("lesson: 003-caching", "lesson: 003-caching/../003-caching"),
        ("lesson: 003-caching", "lesson: /tmp"),
    ],
)
def test_wrong_subject_or_unknown_lesson_is_refused(subject, old, new):
    outside = subject / "x"
    outside.mkdir()
    (outside / "content.html").write_text("<p>x</p>", encoding="utf-8")
    with pytest.raises(TutorError):
        pages.add_points(subject, BLOCK.replace(old, new))
    assert not list(subject.rglob("points.json"))


def test_symlinked_lesson_or_content_is_refused(subject, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "content.html").write_text("<p>secret</p>", encoding="utf-8")
    try:
        (subject / "lessons" / "linked").symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not permitted")
    with pytest.raises(TutorError):
        pages.build(subject, "linked")
    content = subject / "lessons" / LESSON / "content.html"
    content.unlink()
    content.symlink_to(outside / "content.html")
    with pytest.raises(TutorError):
        pages.build(subject, LESSON)
    assert [p.name for p in outside.iterdir()] == ["content.html"]


def test_damaged_points_file_is_never_overwritten(subject):
    pages.add_points(subject, BLOCK)
    path = subject / "lessons" / LESSON / "points.json"
    path.write_text('{"schema": 1, "points": [', encoding="utf-8")
    for action in (
        lambda: pages.add_points(subject, BLOCK),
        lambda: pages.answer(subject, LESSON, "p-7f3a91bc", "x"),
        lambda: pages.build(subject, LESSON),
    ):
        with pytest.raises(TutorError, match="damaged"):
            action()
    assert path.read_text(encoding="utf-8") == '{"schema": 1, "points": ['


def test_build_raises_version_only_when_something_changed(subject):
    page = pages.build(subject, LESSON)
    assert page == (subject / "lessons" / LESSON / "index.html").resolve()
    assert saved(subject)["page_version"] == 1
    first = page.read_bytes()
    pages.build(subject, LESSON)
    assert saved(subject)["page_version"] == 1 and page.read_bytes() == first
    pages.add_points(subject, BLOCK)
    pages.build(subject, LESSON)
    assert saved(subject)["page_version"] == 2
    pages.answer(subject, LESSON, "p-7f3a91bc", "It is retried.\r\n")
    point = saved(subject)["points"][0]
    assert (point["reply"], point["answered_version"]) == ("It is retried.", 3)
    pages.build(subject, LESSON)
    assert saved(subject)["page_version"] == 3
    pages.answer(subject, LESSON, "p-7f3a91bc", "It is retried.")
    pages.build(subject, LESSON)
    assert saved(subject)["page_version"] == 3
    assert saved(subject)["points"][0]["answered_version"] == 3


def test_answer_refuses_unknown_point_and_empty_reply(subject):
    pages.add_points(subject, BLOCK)
    with pytest.raises(TutorError):
        pages.answer(subject, LESSON, "p-ffffffff", "x")
    with pytest.raises(TutorError):
        pages.answer(subject, LESSON, "p-7f3a91bc", "  \n")


@pytest.mark.parametrize(
    "bad",
    [
        "<script>alert(1)</script>",
        "<ScRiPt src=x.js></ScRiPt>",
        '<p onclick="go()">x</p>',
        '<p title="a"onmouseover=go()>x</p>',
        '<svg/onload=go()></svg>',
        '<img src="https://example.com/a.png" alt="">',
        '<img src="//example.com/a.png">',
        '<img src="a.png">',
        '<img src="data:image/png;base64,AA" srcset="https://e.com/a 2x">',
        '<a href="javascript:go()">x</a>',
        '<a href="  JaVa&#x09;Script&colon;go()">x</a>',
        '<a href="data:text/html,x">x</a>',
        '<a href="https://e.com" ping="https://e.com/p">x</a>',
        '<iframe src="https://example.com"></iframe>',
        "<frame>",
        "<object data=x></object>",
        "<embed src=x>",
        "<form action=https://e.com></form>",
        "<input>",
        "<link rel=stylesheet href=https://e.com/a.css>",
        '<meta http-equiv="refresh" content="0;url=https://e.com">',
        '<base href="https://e.com/">',
        "<video src=https://e.com/v></video>",
        '<p style="background:url(https://e.com/a.png)">x</p>',
        '<p style="background:&#117;rl(a.png)">x</p>',
        "<style>p{background:\\75rl(https://e.com/a)}</style>",
        "<style>@import 'https://e.com/a.css';</style>",
        "<style>p{background:image-set('https://e.com/a.png' 1x)}</style>",
        "<svg><style>p{}</style></svg>",
        '<svg><image href="https://e.com/a.png"></image></svg>',
        '<svg><use href="https://e.com/a.svg#x"></use></svg>',
        '<svg><rect fill="url(https://e.com/a.svg#x)"></rect></svg>',
        '<svg><a><set attributeName="href" to="javascript:go()"></set></a></svg>',
        # Text a browser reads differently from a careless checker.
        "<!--><script>go()</script>-->",
        "<!--a--!><script>go()</script>-->",
        "<svg><p></p></svg>",
        "<title><!--</title><script>go()</script>-->",
        "<![CDATA[x]]>",
        "</ p>",
        '<p title="x>text</p>',
        "<!-- never closed",
        "<style>p{}",
        "<template><p>x</p></template>",
        "<textarea></textarea>",
        "</main><p>x</p>",
        "<div><p>x</p>",
        '<p id="tutor-points">x</p>',
        '<p class="tutor-draft">x</p>',
        '<div class="note\ttutor-card">x</div>',
        "<svg><desc><title/></desc></svg>",
        "<svg><title><title/></title></svg>",
        "<svg><desc><g></g></desc></svg>",
        '<section data-section="a"></section><section data-section="a"></section>',
        '<section data-section=""></section>',
    ],
)
def test_build_refuses_scripts_event_handlers_and_remote_loads(subject, bad):
    lesson(subject, LESSON, "<h1>T</h1>\n" + bad)
    with pytest.raises(TutorError, match="content.html"):
        pages.build(subject, LESSON)
    assert not (subject / "lessons" / LESSON / "index.html").exists()


def test_build_accepts_ordinary_lessons(subject):
    good = """<h1>Links &amp; code</h1>
<!-- a note -->
<p>See <a href="https://example.com/a?b=1">the docs</a>, <a href="#x">below</a>
and <a href="../002/index.html" rel="noopener" target="_blank">before</a>. 1 < 2 <= 3.</p>
<pre><code>&lt;script&gt;alert(1)&lt;/script&gt; &lt;p onclick=x&gt; url(https://e.com) @import {{VERSION}}</code></pre>
<p style="color: #246; margin-top:0">styled</p><br/><hr>
<style>.x { background: url(#g) } .y::after { content: "\\2014" }</style>
<img src="data:image/png;base64,iVBORw0KGgo=" alt="dot" width=4>
<svg viewBox="0 0 10 10" role="img"><title>Flow</title><defs><marker id="m">
<path d="M0 0L5 5"/></marker></defs><line x1="0" y1="0" x2="9" y2="9" marker-end="url(#m)"/>
<text x="1" y="1">db</text></svg>
<table><thead><tr><th scope="col">a</th></tr></thead><tbody><tr><td colspan="2">b</td></tr></tbody></table>
<details><summary>Hint</summary><ul><li>one</li></ul></details>
<p class="updated">Updated: clearer wording.</p>
<main><address>Room 1</address></main>
<p class="my-tutor-note">x</p>
<a href="/q?x=1">query</a>
"""
    lesson(subject, LESSON, good)
    page = pages.build(subject, LESSON).read_text(encoding="utf-8")
    assert good.strip() in page  # inserted in one pass, {{VERSION}} untouched
    assert "<title>Links &amp; code</title>" in page


def test_placeholders_in_learner_text_are_left_alone(subject):
    pages.add_points(subject, block(doubt(1, "p-11111111", "{{CONTENT}} {{VERSION}}")))
    page = pages.build(subject, LESSON).read_text(encoding="utf-8")
    assert "{{CONTENT}} {{VERSION}}" in page
    assert page.count("The cache is updated first.") == 1


def test_points_json_cannot_close_the_script_tag(subject):
    text = "</script><b>x <!-- <script>"
    pages.add_points(subject, block(doubt(1, "p-11111111", text)))
    page = pages.build(subject, LESSON).read_text(encoding="utf-8")
    data = re.search(
        r'<script type="application/json" id="tutor-points">(.*?)</script>', page, re.S
    ).group(1)
    assert "<" not in data
    assert json.loads(data)[0]["text"] == text


def test_template_policy_allows_only_its_own_script():
    template = TEMPLATE.read_text(encoding="utf-8")
    (script,) = re.findall(r"<script>(.*?)</script>", template, re.S)
    digest = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode()
    assert "script-src 'sha256-%s'" % digest in template
    assert "default-src 'none'" in template
    assert "{{" not in script


def run(folder, *args, stdin="", env=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT)] + list(args),
        cwd=str(folder),
        input=stdin.encode("utf-8"),
        env=dict(os.environ, **(env or {})),
        capture_output=True,
    )


def test_commands_print_json_and_read_utf8_from_standard_input(subject):
    posix = {"LC_ALL": "en_US.ISO8859-1", "PYTHONUTF8": "0", "PYTHONIOENCODING": "ascii"}
    result = run(subject, "points", "add", stdin=block(doubt(1, "p-11111111", "क्यों?")), env=posix)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["added"] == ["p-11111111"]
    result = run(subject, "points", "answer", LESSON, "p-11111111", stdin="क्योंकि।", env=posix)
    assert result.returncode == 0, result.stderr
    assert saved(subject)["points"][0]["reply"] == "क्योंकि।"
    result = run(subject, "page", "build", LESSON, "--folder", str(subject), env=posix)
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)
    assert Path(output["page"]) == (subject / "lessons" / LESSON / "index.html").resolve()
    assert output["version"] == 1


def test_command_errors_go_to_standard_error(subject):
    result = run(subject, "points", "add", stdin="hello")
    assert result.returncode == 1 and result.stdout == b"" and b"AI Tutor points" in result.stderr
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "points", "add"],
        cwd=str(subject), input=b"\xff\xfe\x00", capture_output=True,
    )
    assert result.returncode == 1 and b"UTF-8" in result.stderr


def test_points_commands_read_a_file(subject, tmp_path):
    pasted = tmp_path / "pasted.txt"
    pasted.write_text(BLOCK, encoding="utf-8-sig")
    added = run(subject, "points", "add", "--file", str(pasted))
    assert added.returncode == 0, added.stderr
    ident = json.loads(added.stdout)["added"][0]
    reply = tmp_path / "reply.txt"
    reply.write_text("A reply with $(x) and `y`.", encoding="utf-8")
    answered = run(subject, "points", "answer", LESSON, ident, "--file", str(reply))
    assert answered.returncode == 0, answered.stderr
    assert saved(subject)["points"][0]["reply"] == "A reply with $(x) and `y`."


@pytest.mark.parametrize("command", [("add",), ("answer", LESSON, "p-7f3a91bc")])
def test_a_file_and_standard_input_together_are_refused(subject, tmp_path, command):
    pasted = tmp_path / "pasted.txt"
    pasted.write_text(BLOCK, encoding="utf-8")
    result = run(subject, "points", *command, "--file", str(pasted), stdin="more")
    assert result.returncode == 1 and b"not both" in result.stderr


@pytest.mark.parametrize("content", [None, b"\xff\xfe\x00"])
def test_an_unreadable_points_file_is_an_error(subject, tmp_path, content):
    path = tmp_path / "pasted.txt"
    if content is not None:
        path.write_bytes(content)
    result = run(subject, "points", "add", "--file", str(path))
    assert result.returncode == 1 and b"Error:" in result.stderr


def test_an_open_silent_pipe_does_not_block_a_file(subject, tmp_path):
    pasted = tmp_path / "pasted.txt"
    pasted.write_text(BLOCK, encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, str(SCRIPT), "points", "add", "--folder", str(subject),
         "--file", str(pasted)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    try:
        assert process.wait(timeout=30) == 0, process.stderr.read()
    finally:
        process.kill()
        process.stdin.close()
        process.stdout.close()
        process.stderr.close()
