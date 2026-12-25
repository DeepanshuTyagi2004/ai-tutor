"""Study pages: the copied points block, points.json and index.html.

Lesson HTML is written by an AI and pasted points come from a chat, so both are
treated as untrusted. Each lesson is a folder lessons/<name>/ holding
content.html (written by the AI) and points.json and index.html (written here).
"""
import contextlib
import html
import json
import re
from pathlib import Path

from . import store
from .store import TutorError

SCHEMA = 1
TEMPLATE = Path(__file__).resolve().parents[2] / "assets" / "page-template.html"
TYPES = {"DOUBT": "doubt", "ANSWER": "answer", "FOLLOW-UP": "followup"}
TARGET_LABELS = {"doubt": "section", "answer": "question", "followup": "reply to"}
POINT_ID = r"p-[0-9a-f]{8}"


# --- the copied block -----------------------------------------------------

_HEADER = re.compile(
    r"([ \t>]*)\[AI Tutor points\] subject: (.+?) \| lesson: (.+?) "
    r"\| page version: (\d+)\s*\Z"
)
_POINT = re.compile(
    r"(\d+)\. (DOUBT|ANSWER|FOLLOW-UP) \(id: (%s)\) \| "
    r"(section|question|reply to): (.+?)\s*\Z" % POINT_ID
)
_BOUNDARY = re.compile(r"\d+\.(\s|\Z)|\[end of")  # also a damaged heading
_END = re.compile(r"\[end of points: (\d+)\]\s*\Z")
_QUOTE = re.compile(r'Quote: "(.*)"\s*\Z')


def _lines(text: str) -> list:
    return re.split(r"\r\n|\r|\n", text)


def _without_mark(text: str) -> str:
    """Drop a leading byte order mark. One inside the text is the writer's own."""
    return text[1:] if text.startswith("\ufeff") else text


def _clean(lines: list) -> str:
    """Drop trailing spaces and the empty lines around a text."""
    return "\n".join(line.rstrip() for line in lines).strip("\n")


def parse_points(text: str) -> tuple:
    """Read a pasted block. Returns (header, points, problems).

    Only complete points are returned: every line of a point is indented, and
    the next point or the end line follows it. Text around the block is ignored.
    """
    lines = _lines(_without_mark(text))
    for start, line in enumerate(lines):
        found = _HEADER.match(line)
        if found:
            break
    else:
        raise TutorError(
            "This text holds no complete '[AI Tutor points] subject: ... | lesson: "
            "... | page version: N' line. Copy the points from the page again."
        )
    prefix, subject, lesson, version = found.groups()
    header = {"subject": subject, "lesson": lesson, "version": int(version)}

    body = []  # the block's lines, without any quoting or indentation around it
    for line in lines[start + 1:]:
        if prefix and line.startswith(prefix):
            line = line[len(prefix):]
        elif line.rstrip() == prefix.rstrip():
            line = ""
        # Some chats turn the indentation into non-breaking spaces.
        body.append(re.sub(r"\A[ \u00a0]{3}", "   ", line))

    points, problems = [], []
    current, damage = None, None
    seen = 0  # headings, including damaged points

    def finish(complete):
        if current is None:
            return
        name = "Point %s (%s)" % (current["number"], current["id"])
        rows = current["rows"]
        quote = _QUOTE.match(rows[0]) if rows else None
        if quote:
            rows = rows[1:]
        written = _clean(rows)
        if damage:
            problems.append("%s was not saved: %s" % (name, damage))
        elif not complete:
            problems.append("%s was not saved: it is cut off." % name)
        elif not written:
            problems.append("%s was not saved: it has no text." % name)
        else:
            points.append(
                {
                    "id": current["id"],
                    "type": current["type"],
                    "target": current["target"],
                    "quote": quote.group(1) if quote else "",
                    "text": written,
                }
            )

    ended = False
    for position, line in enumerate(body):
        if _BOUNDARY.match(line):
            finish(True)
            current, damage = None, None
            end = _END.match(line)
            if end:
                ended = True
                if int(end.group(1)) != seen:
                    problems.append(
                        "The block says it has %s points but %d were found. Copy "
                        "the points from the page again." % (end.group(1), seen)
                    )
                if any(_HEADER.match(later) for later in body[position + 1:]):
                    problems.append(
                        "There is more than one block. Only the first was read; "
                        "paste each other block on its own."
                    )
                break
            seen += 1
            found = _POINT.match(line)
            if found and TARGET_LABELS[TYPES[found.group(2)]] == found.group(4):
                number, kind, ident, _, target = found.groups()
                current = {
                    "number": number,
                    "type": TYPES[kind],
                    "id": ident,
                    "target": target,
                    "rows": [],
                }
            else:
                problems.append("A point has a damaged first line: %r" % line[:80])
        elif current is not None:
            if not line.strip() or line.startswith("   "):
                current["rows"].append(line[3:])
            else:
                damage = "a line in it is not indented: %r" % line[:80]
    if not ended:
        finish(False)
        problems.append(
            "The block has no '[end of points: N]' line, so it may be cut off. "
            "Copy the points from the page again."
        )
    return header, points, problems


# --- points.json ----------------------------------------------------------


def _inside(lesson_dir: Path, name: str) -> Path:
    """A file of a lesson. A symlink that leads out of the lesson is refused."""
    path = lesson_dir / name
    try:
        path.resolve().relative_to(lesson_dir)
    except (OSError, ValueError, RuntimeError):
        raise TutorError("%s leads outside the lesson folder." % path)
    return path


def _lesson_dir(folder: Path, lesson: str) -> Path:
    """The folder of one lesson. It must be a real folder directly in lessons/."""
    refused = TutorError(
        "%r is not a lesson of this subject. Give the name of a folder in lessons/ "
        "that holds content.html." % lesson
    )
    if lesson in ("", ".", "..") or re.search(r'[/\\:|"<>\x00-\x1f]', lesson):
        raise refused
    try:
        # Not resolved, so a lessons/ symlink that leads elsewhere is refused.
        lessons = Path(folder).resolve() / "lessons"
        target = (lessons / lesson).resolve()
        if target.parent != lessons or target.name != lesson:
            raise refused
        if not _inside(target, "content.html").is_file():
            raise refused
    except (OSError, ValueError, RuntimeError):
        raise refused
    return target


def _check(data: dict) -> None:
    schema = data.get("schema")
    if type(schema) is int and schema > SCHEMA:
        raise TutorError(
            "This lesson was saved by a newer version of AI Tutor. Please update "
            "the plugin."
        )
    if type(schema) is not int or schema != SCHEMA:
        raise ValueError("unknown schema")
    if type(data.get("page_version")) is not int:
        raise ValueError("'page_version' is missing or has the wrong type")
    if not isinstance(data.get("points"), list):
        raise ValueError("'points' is missing or has the wrong type")
    for point in data["points"]:
        if not (
            isinstance(point, dict)
            and point.get("type") in TARGET_LABELS
            and all(
                isinstance(point.get(key), str)
                for key in ("id", "target", "quote", "text")
            )
            and isinstance(point.get("reply"), (str, type(None)))
            and type(point.get("answered_version")) in (int, type(None))
        ):
            raise ValueError("a point is incomplete or has the wrong type")


@contextlib.contextmanager
def _edit_points(lesson_dir: Path):
    path = _inside(lesson_dir, "points.json")
    if not path.exists():
        store.create_json(path, {"schema": SCHEMA, "page_version": 0, "points": []})
    with store.edit_json(path, _check) as data:
        yield data


def add_points(folder: Path, text: str) -> dict:
    """Save the points of a pasted block. Saved text and replies never change."""
    header, points, problems = parse_points(text)
    subject = store.load(folder)["subject"]
    if header["subject"] != subject:
        raise TutorError(
            "These points are for the subject %r, but this folder holds %r. Nothing "
            "was saved." % (header["subject"], subject)
        )
    lesson_dir = _lesson_dir(folder, header["lesson"])
    added, existing = [], []
    with _edit_points(lesson_dir) as data:
        saved = {point["id"]: point for point in data["points"]}
        for point in points:
            old = saved.get(point["id"])
            if old is None:
                record = dict(point, reply=None, answered_version=None)
                data["points"].append(record)
                saved[point["id"]] = record
                added.append(point["id"])
                continue
            if point["id"] not in existing and point["id"] not in added:
                existing.append(point["id"])
            if any(old[key] != point[key] for key in point):
                problems.append(
                    "Point %s was already saved with different text. The saved text "
                    "was kept." % point["id"]
                )
    return {
        "lesson": header["lesson"],
        "added": added,
        "existing": existing,
        "problems": problems,
    }


def answer(folder: Path, lesson: str, point_id: str, reply: str) -> int:
    """Set the reply to a point. Returns the page version that shows it as new."""
    reply = _clean(_lines(_without_mark(reply)))
    if not reply:
        raise TutorError("The reply is empty.")
    store.load(folder)
    with _edit_points(_lesson_dir(folder, lesson)) as data:
        for point in data["points"]:
            if point["id"] == point_id:
                break
        else:
            raise TutorError("Lesson %s has no point %r." % (lesson, point_id))
        if point["reply"] != reply:
            point["reply"] = reply
            point["answered_version"] = data["page_version"] + 1
        return point["answered_version"]


# --- lesson HTML ----------------------------------------------------------

_SPACE = r"[ \t\n\f\r]"
_NAME = r"[^ \t\n\f\r\"'<>/=`]+"
_VALUE = r"\"[^\"]*\"|'[^']*'|[^ \t\n\f\r\"'=<>`]+"


def _start_pattern(value: str) -> str:
    """A whole start tag, given what an attribute value may look like."""
    return r"<([A-Za-z][A-Za-z0-9-]*)((?:(?:%s|/)+%s(?:%s*=%s*(?:%s))?)*)(?:%s)*(/?)>" % (
        _SPACE, _NAME, _SPACE, _SPACE, value, _SPACE
    )


_START = re.compile(_start_pattern(_VALUE))
_ATTRIBUTE = re.compile(r"(%s)(?:%s*=%s*(%s))?" % (_NAME, _SPACE, _SPACE, _VALUE))
# A tag that fails only because an unquoted value holds '='.
_START_UNQUOTED_EQUALS = re.compile(_start_pattern(_VALUE.replace("=<", "<")))
_CLOSE = re.compile(r"</([A-Za-z][A-Za-z0-9-]*)%s*>" % _SPACE)

_VOID = frozenset("br hr img wbr col".split())
_HTML_TAGS = _VOID | frozenset(
    "h1 h2 h3 h4 h5 h6 p section div span article aside header footer nav ul ol li "
    "dl dt dd table thead tbody tfoot tr th td caption colgroup pre code kbd samp var "
    "em strong b i u s small sub sup mark del ins blockquote q cite abbr dfn time "
    "figure figcaption details summary a style svg main address".split()
)
_SVG_TAGS = frozenset(
    "svg g path rect circle ellipse line polyline polygon text tspan title desc defs "
    "marker lineargradient radialgradient stop clippath mask pattern use a".split()
)
# Attributes that can load something or run something.
_URL_ATTRIBUTES = frozenset(
    "src srcset href xlink:href action formaction background poster data ping srcdoc "
    "lowsrc dynsrc code codebase cite longdesc usemap manifest profile archive "
    "xml:base".split()
)


def _check_css(css: str) -> "str | None":
    """What must be removed from a piece of CSS, or None."""

    def unescape(match):
        digits = match.group(1)
        if not digits:
            return match.group(2)
        number = int(digits, 16)
        return chr(number) if number < 0x110000 else "?"

    css = re.sub(r"\\(?:([0-9a-fA-F]{1,6})[ \t\n\f\r]?|([^\n]))", unescape, css)
    css = css.lower()
    if "@import" in css:
        return "@import"
    if re.search(r"url\((?![ \t\n\f\r]*[\"']?[ \t\n\f\r]*(?:#|data:))", css):
        return "url(...) that loads a file or address (only data: and #id work)"
    found = re.search(
        r"image-set\(|image\(|cross-fade\(|src\(|element\(|expression\(|-moz-binding"
        r"|behavior[ \t]*:",
        css,
    )
    return found.group().rstrip("( :") if found else None


def _scheme(url: str) -> str:
    """The scheme as a browser reads it, or '' for a relative address."""
    url = re.sub(r"[\t\n\r]", "", url).strip("".join(map(chr, range(33))))
    found = re.match(r"([A-Za-z][A-Za-z0-9+.-]*):", url)
    return found.group(1).lower() if found else ""


def _check_attribute(tag, name, value, in_svg):
    if name.startswith("on"):
        return "the %s event handler on <%s>" % (name, tag)
    if name in _URL_ATTRIBUTES:
        link = tag == "a" and name in ("href", "xlink:href")
        if link or name == "cite":
            if _scheme(value) in ("", "http", "https", "mailto"):
                return None
            return "the %s: link in <%s %s>" % (_scheme(value), tag, name)
        if tag == "img" and name == "src":
            if value.strip().lower().startswith("data:image/"):
                return None
            return "the <img> that loads a file (use a data: image or inline SVG)"
        if in_svg and name in ("href", "xlink:href") and value.startswith("#"):
            return None
        return "the %s attribute on <%s>" % (name, tag)
    if name == "style" or (in_svg and ("url" in value.lower() or "\\" in value)):
        found = _check_css(value)
        return "%s in the %s of <%s>" % (found, name, tag) if found else None
    return None


def _check_content(content: str) -> None:
    """Refuse lesson HTML that could run code, load anything or break the page.

    This accepts a strict subset of HTML: every element it allows is closed in
    order, and anything a browser might read differently is refused. So it does
    not depend on guessing how a browser repairs broken markup.
    """
    problems = {}  # what is wrong -> the lines it is on
    stack = []  # open elements as (name, line)
    boxes = set()
    position = 0

    def problem(at, what):
        lines = problems.setdefault(what, [])
        line = content.count("\n", 0, at) + 1
        if line not in lines:
            lines.append(line)

    if "\x00" in content:
        problem(content.index("\x00"), "a NUL character")
    while True:
        at = content.find("<", position)
        if at < 0:
            break
        position = at + 1
        follows = content[position:position + 1]
        if not (follows in ("/", "!", "?") or re.match(r"[A-Za-z]", follows)):
            continue  # a browser shows this '<' as text
        if content.startswith("<!--", at):
            end = content.find("-->", at + 4)
            inner = content[at + 4:end]
            if end < 0 or inner.startswith((">", "->")) or "--!>" in inner:
                problem(at, "the broken or unclosed comment")
                break
            position = end + 3
            continue
        if follows == "/":
            found = _CLOSE.match(content, at)
            name = found.group(1).lower() if found else None
            if name and stack and stack[-1][0] == name:
                stack.pop()
                position = found.end()
                continue
            if name:
                expected = "close <%s> first" % stack[-1][0] if stack else "remove it"
                problem(at, "the unmatched </%s> (%s)" % (name, expected))
            else:
                problem(at, "the broken closing tag")
            break
        found = _START.match(content, at)
        if not found:
            if _START_UNQUOTED_EQUALS.match(content, at):
                problem(at, "the unquoted value that contains '=' (put it in quotes)")
            else:
                problem(at, "the broken tag or declaration (write &lt; to show a '<')")
            break
        position = found.end()
        tag = found.group(1).lower()
        in_svg = tag == "svg" or any(name == "svg" for name, _ in stack)
        # A browser reads an element here as HTML, and <title> then eats the page.
        if in_svg and stack and stack[-1][0] in ("desc", "title"):
            problem(at, "the <%s> element inside <%s> (use text only)" % (tag, stack[-1][0]))
            break
        if tag not in (_SVG_TAGS if in_svg else _HTML_TAGS):
            problem(at, "the <%s> element%s" % (tag, " inside <svg>" if in_svg else ""))
            break
        for attribute in _ATTRIBUTE.finditer(found.group(2)):
            name = attribute.group(1).lower()
            value = attribute.group(2) or ""
            if value[:1] in ("'", '"'):
                value = value[1:-1]
            value = html.unescape(value)
            wrong = _check_attribute(tag, name, value, in_svg)
            if wrong:
                problem(at, wrong)
            elif name == "id" and value.startswith("tutor-"):
                problem(at, "the id %r (ids starting 'tutor-' are reserved)" % value)
            elif name == "class" and re.search(r"(?:\A|%s)tutor-" % _SPACE, value):
                problem(at, "the class %r (classes starting 'tutor-' are reserved)" % value)
            elif name in ("data-section", "data-question"):
                if not value.strip() or value != value.strip() or "\n" in value:
                    problem(at, "the empty or padded %s" % name)
                elif (name, value) in boxes:
                    problem(at, "the repeated %s=%r" % (name, value))
                boxes.add((name, value))
        if tag == "style":
            end = re.compile(r"</style%s*>" % _SPACE, re.I).search(content, position)
            css = content[position:end.start()] if end else ""
            if not end or "<" in css:
                problem(at, "the unclosed <style>, or the '<' inside it")
                break
            wrong = _check_css(css)
            if wrong:
                problem(at, "%s in <style>" % wrong)
            position = end.end()
        elif tag not in _VOID and not (in_svg and found.group(3)):
            stack.append((tag, at))
    if not problems:
        for tag, at in stack:
            problem(at, "the unclosed <%s> (add </%s>)" % (tag, tag))
    if problems:
        listed = [
            "line%s %s: %s"
            % ("s" if len(lines) > 1 else "", ", ".join(map(str, lines)), what)
            for what, lines in list(problems.items())[:10]
        ]
        raise TutorError(
            "content.html cannot be used. Remove or fix: %s." % "; ".join(listed)
        )


# --- building -------------------------------------------------------------


def _title(content: str, lesson: str) -> str:
    found = re.search(r"<h1\b[^>]*>(.*?)</h1\s*>", content, re.I | re.S)
    text = html.unescape(re.sub(r"<[^>]*>", "", found.group(1))) if found else ""
    return " ".join(text.split()) or lesson


def _render(template, subject, lesson, content, data, version) -> str:
    points = json.dumps(data["points"], ensure_ascii=False)
    for character in "<>&\u2028\u2029":
        points = points.replace(character, "\\u%04x" % ord(character))
    values = {
        "TITLE": html.escape(_title(content, lesson)),
        "SUBJECT": html.escape(subject),
        "LESSON": html.escape(lesson),
        "VERSION": str(version),
        "CONTENT": content.strip(),
        "POINTS_JSON": points,
    }
    # One pass, so placeholders inside the lesson or a point are left alone.
    return re.sub(
        r"\{\{(%s)\}\}" % "|".join(values), lambda m: values[m.group(1)], template
    )


def build(folder: Path, lesson: str) -> Path:
    """Write lessons/<lesson>/index.html. The version rises only on a change."""
    subject = store.load(folder)["subject"]
    lesson_dir = _lesson_dir(folder, lesson)
    try:
        content = _inside(lesson_dir, "content.html").read_text(encoding="utf-8-sig")
    except UnicodeError:
        raise TutorError("%s is not UTF-8 text." % (lesson_dir / "content.html"))
    _check_content(content)
    template = TEMPLATE.read_text(encoding="utf-8")
    page = lesson_dir / "index.html"
    with _edit_points(lesson_dir) as data:
        version = data["page_version"]
        rendered = _render(template, subject, lesson, content, data, version)
        try:
            unchanged = version > 0 and page.read_text(encoding="utf-8") == rendered
        except (OSError, UnicodeError):
            unchanged = False
        if not unchanged:
            data["page_version"] = version + 1
            store.write_text(
                page,
                _render(template, subject, lesson, content, data, version + 1),
            )
    return page


def page_version(folder: Path, lesson: str) -> int:
    path = _inside(_lesson_dir(folder, lesson), "points.json")
    return store.read_json(path, _check)["page_version"]
