"""Check that a specialist file is complete.

Specialist files are written by an AI and may be shared, so parsing forgives
harmless variation in layout and is strict about missing content. Each problem
says what to fix. This module reads no files and treats the text as data.
"""
import re
from datetime import date

from . import rules
from .store import ID_RULE, is_id

SECTIONS = (
    "Scope",
    "Concepts",
    "Levels",
    "Judging requirements",
    "Assignment types",
    "Accepted submissions",
    "Ways to check work",
    "Defence prompts",
    "Interview questions",
    "Common misconceptions",
    "Safety notes",
    "Sources",
    "Changes",
)
COLUMNS = ("id", "meaning", "requires")
# The blanks in references/specialist-format.md. A test keeps the two equal.
PLACEHOLDERS = (
    "<what this area teaches and checks>",
    "<what it leaves to other areas>",
    "<first-concept>",
    "<what it covers>",
    "<next-concept>",
    "<what the learner does to recall and explain>",
    "<what they apply with help>",
    "<what they apply alone>",
    "<what new constraint they handle and defend>",
    "<a common requirement>",
    "<what in a submission shows it>",
    "<what shows that>",
    "<a kind of task this area sets>",
    "<the forms of work you accept>",
    "<how you check the work>",
    "<what you cannot verify>",
    "<a question that makes them justify a decision>",
    "<1 to 4>",
    "<a question asked at that level>",
    "<a wrong belief learners often hold>",
    "<a safety rule for work in this area, or that `safety.md` is enough>",
    "<https link>",
    "<what it supports>",
    "<YYYY-MM-DD>",
    "<why>",
)

_LINK = re.compile(r"https?://[^\s<>()\[\]|]+")
_DATE = re.compile(r"(?<![0-9])[0-9]{4}-[0-9]{2}-[0-9]{2}(?![0-9])")
_ENTRY = re.compile(r"\s*(?:[-*+]\s|[0-9]+[.)]\s|\||#)")
_BULLET = re.compile(r"\s*(?:[-*+]|[0-9]+[.)])\s")
_LEVEL = re.compile(
    r"\s*(?:[-*+]\s+|(?P<hashes>#{3,6})\s*|(?P<cell>\|)\s*)?[*_`]*"
    r"(?P<word>level\s*)?(?P<number>[1-4])(?![0-9]|\.[0-9])(?P<rest>.*)",
    re.I,
)
# What may stand between a level number and its description: a gloss such as
# `(recall)`, or, after the word "Level", a one-word title such as `Recall`.
_GLOSS = re.compile(r"[*_`]*\s*\([^()]*\)")
_TITLE = re.compile(r"\s+[^\W\d_]+(?=[*_`]*\s*[:|—–]|[*_`]*\s+-\s)")
_SEPARATOR = re.compile(r"\s*(?:[*_`:.)|\-–—]|\Z)")
_BARE_IN_MIXED = re.compile(r"[*_`]*\s*(?:[:|\-–—]|\Z)")


def check(text: str, area: str = None) -> list:
    """Every problem found. `area`, if given, is the file name without `.md`."""
    return read(text, area)[0]


def read(text: str, area: str = None):
    """(problems, concepts). Concepts maps each id in the table to the ids it
    requires; use it only when there are no problems."""
    lines = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    fields, body = _front_matter(lines.split("\n"))
    if fields is None:
        return [
            "The file must start with front matter: a `---` line, then `area:`, "
            "`version:` and `sourced:`, then another `---` line."
        ], {}
    problems, concepts = [], {}
    version = _check_fields(fields, area, problems)
    sections = _sections(body, problems)
    if "Concepts" in sections:
        concepts = _check_concepts(sections["Concepts"], problems)
    if "Levels" in sections and _has_content(sections["Levels"]):
        _check_levels(sections["Levels"], problems)
    if "Sources" in sections:
        _check_sources(sections["Sources"], fields.get("sourced"), problems)
    if "Changes" in sections and version and version > 1:
        _check_changes(sections["Changes"], version, problems)
    _check_placeholders(sections, problems)
    return problems, concepts


def _check_placeholders(sections: dict, problems: list) -> None:
    """Report blanks of the format left in place. Other `<...>` text is real."""
    for name, lines in sections.items():
        text = re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.S)
        problems.extend(
            "Replace the placeholder `%s` in `## %s`." % (blank, name)
            for blank in PLACEHOLDERS
            if blank in text
        )


def _front_matter(lines: list):
    """(fields, the lines after them), or (None, lines) if there is none."""
    start = next((n for n, line in enumerate(lines) if line.strip()), None)
    if start is None or lines[start].strip() != "---":
        return None, lines
    fields = {}
    for end in range(start + 1, len(lines)):
        if lines[end].strip() == "---":
            return fields, lines[end + 1:]
        key, separator, value = lines[end].partition(":")
        if separator:
            fields[key.strip().lower()] = value.strip().strip("\"'").strip()
    return None, lines


def _check_fields(fields: dict, area, problems: list):
    """Check the front matter and return the version, or None if it is bad."""
    named = fields.get("area")
    if not named:
        problems.append("Add `area:` to the front matter, the file name without `.md`.")
    elif not is_id(named):
        problems.append("`area: %s` must use only %s." % (named, ID_RULE))
    elif area is not None and named != area:
        problems.append(
            "The front matter says `area: %s` but the file is %s.md. Make them "
            "match." % (named, area)
        )
    version = None
    if not fields.get("version"):
        problems.append("Add `version:` to the front matter. A new file is version 1.")
    elif re.match(r"[1-9][0-9]{0,5}\Z", fields["version"]):
        version = int(fields["version"])
    else:
        problems.append(
            "`version: %s` must be a whole number, 1 or more." % fields["version"]
        )
    fields["sourced"] = fields.get("sourced", "").lower()
    if fields["sourced"] not in ("yes", "no"):
        problems.append("Set `sourced:` in the front matter to `yes` or `no`.")
    return version


def _sections(lines: list, problems: list) -> dict:
    """The lines under each `##` heading. Headings in code blocks do not count."""
    names = {name.lower(): name for name in SECTIONS}
    sections, order, current, fence = {}, [], None, None
    for line in lines:
        # A backtick later on the line means inline code, not a fence.
        mark = re.match(r" {0,3}(`{3,}(?![^`]*`)|~{3,})", line)
        if fence:
            if mark and mark.group(1).startswith(fence) and not line[mark.end():].strip():
                fence = None
        elif mark:
            fence = mark.group(1)
        else:
            heading = re.match(r" {0,3}##(?!#)\s*(.*)", line)
            if heading:
                title = heading.group(1).rstrip().rstrip("#:").rstrip()
                name = names.get(" ".join(title.lower().split()))
                current = None
                if name is None:
                    problems.append(
                        "`## %s` is not a specialist section. Use `###` for a "
                        "heading inside a section." % title
                    )
                elif name in sections:
                    problems.append("`## %s` appears twice. Merge the two." % name)
                    current = sections[name]
                else:
                    current = sections[name] = []
                    order.append(name)
                continue
        if current is not None:
            current.append(line)
    if fence:
        problems.append("A %s code block is not closed. Close it." % fence)

    for name in SECTIONS:
        if name not in sections:
            problems.append("Add the section `## %s`." % name)
        elif not _has_content(sections[name]):
            problems.append("The section `## %s` is empty. Fill it in." % name)
    expected = [name for name in SECTIONS if name in sections]
    for found, wanted in zip(order, expected):
        if found != wanted:
            problems.append(
                "`## %s` is out of order: `## %s` belongs there. The order is: %s."
                % (found, wanted, ", ".join(SECTIONS))
            )
            break
    return sections


def _has_content(lines: list) -> bool:
    """True if there is more than blank lines, sub-headings and placeholders."""
    # Comments are removed here only, so a literal `<!--` in one section
    # cannot hide the sections after it.
    text = re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.S)
    for line in text.split("\n"):
        if re.match(r"\s*(#|```[^`]*\Z|~~~)", line):
            continue
        words = re.sub(r"\A\s*(?:[-*+]|[0-9]+[.)])\s+", "", line)
        if any(c.isalnum() for c in words) and not re.match(
            r"\W*(todo|tbd)\W*\Z", words, re.I
        ):
            return True
    return False


def _cells(line: str) -> list:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line)]


def _plain(cell: str) -> str:
    return cell.strip("`* ")


def _table(lines: list):
    """The concept table as (header, rows, whether there is a second one).

    The table ends at a heading, or where a new table starts after a gap.
    """
    header, rows, piped, ended, second = None, [], False, False, False
    previous, gap, after_gap = None, False, False  # about the last table line
    for line in lines:
        if header is not None and re.match(r"\s*#{1,6}(\s|\Z)", line):
            ended = True
        if "|" not in line:
            gap = True
            continue
        cells = _cells(line)
        names = [_plain(cell).lower() for cell in cells]
        if header is None:
            if set(COLUMNS) <= set(names):
                header, piped = names, line.strip().startswith("|")
                gap = False
        elif ended:
            second = second or set(COLUMNS) <= set(names)
        elif piped and not line.strip().startswith("|"):
            gap = True  # prose that happens to contain a `|`
        elif all(re.match(r":?-+:?\Z", cell) for cell in cells):
            if rows and after_gap:  # the line above was a new table's header
                ended = True
                second = set(COLUMNS) <= set(previous)
                if previous != header:
                    rows.pop()
        else:
            if names != header:
                rows.append(cells)
            previous, after_gap, gap = names, gap, False
    return header, rows, second


def _check_concepts(lines: list, problems: list) -> dict:
    """Check the table and return {id: ids it requires}."""
    header, rows, second = _table(lines)
    if header is None:
        problems.append(
            "`## Concepts` needs a table with the columns id, meaning and requires."
        )
        return {}
    if second:
        problems.append(
            "`## Concepts` has a second concept table. Put all concepts in one "
            "table."
        )
    if not rows:
        problems.append("The concept table needs at least one concept.")
    requires = {}
    for number, cells in enumerate(rows, 1):
        if len(cells) != len(header):
            problems.append(
                "Concept row %d has %d cells, not %d. Write `none` for no "
                "prerequisite, and `\\|` for a `|` inside a cell."
                % (number, len(cells), len(header))
            )
            continue
        row = dict(zip(header, cells))
        id = _plain(row["id"])
        if not id:
            problems.append("Concept row %d has no id." % number)
            continue
        if not is_id(id):
            problems.append(
                "The concept id %r must use only %s, such as http-basics."
                % (id, ID_RULE)
            )
        if id in requires:
            problems.append("The concept id %r is used twice." % id)
        if not _plain(row["meaning"]):
            problems.append("The concept %r has no meaning." % id)
        needed = [_plain(part) for part in row["requires"].split(",")]
        requires[id] = [
            part for part in needed if part.lower() not in ("", "none", "-", "—", "–")
        ]
    for id, needed in requires.items():
        if id in needed:
            problems.append("The concept %r requires itself. Remove that." % id)
        problems.extend(
            "The concept %r requires %r, which is not an id in the table."
            % (id, other)
            for other in needed
            if other not in requires
        )
    others = {id: [o for o in needed if o != id] for id, needed in requires.items()}
    problems.extend(
        "The prerequisites form a loop: %s. Remove one of them." % " -> ".join(loop)
        for loop in rules.loops(others)
    )
    return requires


def _level_labels(lines: list) -> list:
    """(line number, match, text after the gloss) for each line naming a level.

    Once any label says "Level", a bare number is a label only if its line is
    laid out like one of those, so that numbered content is not read as levels.
    """
    found = []
    for position, line in enumerate(lines):
        label = _LEVEL.match(line)
        if not label:
            continue
        rest = label["rest"]
        extra = _GLOSS.match(rest) or (label["word"] and _TITLE.match(rest))
        if extra:
            rest = rest[extra.end():]
        if label["hashes"] or _SEPARATOR.match(rest):
            found.append((position, label, rest))

    def layout(label):
        line = label.string
        indent = len(line) - len(line.lstrip())
        return indent, label["hashes"] or line.lstrip()[0] in "-*+|" and line.lstrip()[:2]

    worded = [layout(label) for _, label, _ in found if label["word"]]
    if not worded:
        return found
    return [
        (position, label, rest)
        for position, label, rest in found
        if label["word"]
        or layout(label) in worded and _BARE_IN_MIXED.match(rest)
    ]


def _check_levels(lines: list, problems: list) -> None:
    text = re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.S)
    lines = text.split("\n")
    labels = _level_labels(lines)
    starts = {position for position, _, _ in labels}

    described = set()
    for position, label, rest in labels:
        # A heading is a title, so its description must be below it.
        body = [] if label["hashes"] else [rest]
        if not label["cell"]:  # a table row holds its own text
            depth = len(label["hashes"] or "") or 6
            for n in range(position + 1, len(lines)):
                heading = re.match(r"\s*(#+)\s", lines[n])
                if n in starts or (heading and len(heading.group(1)) <= depth):
                    break
                body.append(lines[n])
        if _has_content(body):
            described.add(label["number"])
    missing = [number for number in "1234" if number not in described]
    if missing:
        problems.append(
            "`## Levels` needs a line for each of levels 1 to 4, such as "
            "`- 1: what the learner does.` Missing: %s." % ", ".join(missing)
        )


def _entries(lines: list) -> list:
    """List items, table rows and paragraphs, with wrapped lines joined.

    Lines indented deeper than a list item belong to it, unless they are a
    second linked item, which is its own source.
    """
    entries, joining, bullet = [], False, None
    for line in lines:
        line = line.expandtabs(4)
        if not line.strip():
            joining = False
            continue
        depth = len(line) - len(line.lstrip())
        starts = _ENTRY.match(line)
        child = bullet is not None and depth > bullet
        if child:
            joining = not (
                starts and _LINK.search(line) and _LINK.search(entries[-1])
            )
        elif starts:
            joining = False
        if joining:
            entries[-1] += " " + line.strip()
        else:
            entries.append(line.strip())
            bullet = depth if _BULLET.match(line) else None
            joining = True
    return entries


def _has_date(entry: str) -> bool:
    for found in _DATE.findall(_LINK.sub("", entry)):
        try:
            date.fromisoformat(found)
            return True
        except ValueError:
            pass
    return False


def _check_sources(lines: list, sourced: str, problems: list) -> None:
    if sourced == "no":
        if not re.search(r"\bunsourced\b", "\n".join(lines), re.I):
            problems.append(
                "The file says `sourced: no`, so `## Sources` must say "
                "\"Unsourced\" and why."
            )
        return
    if sourced != "yes":
        return  # already reported
    linked = [entry for entry in _entries(lines) if _LINK.search(entry)]
    if not linked:
        problems.append(
            "The file says `sourced: yes`, so `## Sources` needs a link "
            "(https://...). With no opened source, set `sourced: no`."
        )
    problems.extend(
        "Add the date you opened %s, as YYYY-MM-DD, on the same list item."
        % _LINK.search(entry).group(0)
        for entry in linked
        if not _has_date(entry)
    )


def _check_changes(lines: list, version: int, problems: list) -> None:
    label = re.compile(
        r"[\s\-*+|#]*(?:version\s*|v)%d(?![0-9]|\.[0-9])" % version, re.I
    )
    spaced = []
    for line in lines:  # a heading is its own entry, not joined to the text below
        spaced.append(line)
        if re.match(r"\s*#", line):
            spaced.append("")
    entries = _entries(spaced)
    for position, entry in enumerate(entries):
        found = label.match(entry)
        if not found:
            continue
        reason = [entry[found.end():]]
        depth = len(entry) - len(entry.lstrip("#"))
        if depth:  # the reason may be listed under the heading
            for following in entries[position + 1:]:
                hashes = len(following) - len(following.lstrip("#"))
                if 0 < hashes <= depth:
                    break
                if not hashes:  # a heading inside the entry is not a reason
                    reason.append(following)
        if re.search(r"[^\W\d_]", " ".join(reason)):
            return
    problems.append(
        "`## Changes` needs a line for version %d with the reason, such as "
        "`- version %d: what was corrected.`" % (version, version)
    )
