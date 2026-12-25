"""Check that a specialist file is complete.

Specialist files are written by an AI and may be shared, so parsing forgives
harmless variation in layout and is strict about missing content. Each problem
says what to fix. This module reads no files and treats the text as data.
"""
import re
from datetime import date

from . import rules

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

_LINK = re.compile(r"https?://[^\s<>()\[\]|]+")
_DATE = re.compile(r"(?<![0-9])[0-9]{4}-[0-9]{2}-[0-9]{2}(?![0-9])")
_ENTRY = re.compile(r"\s*(?:[-*+]\s|[0-9]+[.)]\s|\||#)")


def check(text: str, area: str = None) -> list:
    """Every problem found. `area`, if given, is the file name without `.md`."""
    lines = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    fields, body = _front_matter(lines.split("\n"))
    if fields is None:
        return [
            "The file must start with front matter: a `---` line, then `area:`, "
            "`version:` and `sourced:`, then another `---` line."
        ]
    problems = []
    version = _check_fields(fields, area, problems)
    sections = _sections(body, problems)
    if "Concepts" in sections:
        _check_concepts(sections["Concepts"], problems)
    if "Sources" in sections:
        _check_sources(sections["Sources"], fields.get("sourced"), problems)
    if "Changes" in sections and version and version > 1:
        _check_changes(sections["Changes"], version, problems)
    return problems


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
        mark = re.match(r" {0,3}(`{3,}|~{3,})", line)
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
        if re.match(r"\s*(#|```|~~~)", line):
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
    """The concept table as (header, rows), or (None, []) if there is none."""
    header, rows, piped = None, [], False
    for line in lines:
        if "|" not in line:
            continue
        cells = _cells(line)
        names = [_plain(cell).lower() for cell in cells]
        if header is None:
            if set(COLUMNS) <= set(names):
                header, piped = names, line.strip().startswith("|")
        elif piped and not line.strip().startswith("|"):
            continue  # prose that happens to contain a `|`
        elif names != header and not all(re.match(r":?-+:?\Z", c) for c in cells):
            rows.append(cells)
    return header, rows


def _check_concepts(lines: list, problems: list) -> None:
    header, rows = _table(lines)
    if header is None:
        problems.append(
            "`## Concepts` needs a table with the columns id, meaning and requires."
        )
        return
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
        if id.split() != [id] or "," in id:
            problems.append(
                "The concept id %r must be one word, such as http-basics." % id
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


def _entries(lines: list) -> list:
    """List items, table rows and paragraphs, with wrapped lines joined."""
    entries, joining = [], False
    for line in lines:
        if not line.strip():
            joining = False
        elif joining and not _ENTRY.match(line):
            entries[-1] += " " + line.strip()
        else:
            entries.append(line.strip())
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
    entry = re.compile(
        r"[\s\-*+|#]*(?:version\s*|v)%d(?![0-9.]).*[^\W\d_]" % version, re.I
    )
    if not any(entry.match(line) for line in _entries(lines)):
        problems.append(
            "`## Changes` needs a line for version %d with the reason, such as "
            "`- version %d: what was corrected.`" % (version, version)
        )
