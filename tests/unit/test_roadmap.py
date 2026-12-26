"""`roadmap apply` records an approved roadmap in one step, and `find` and
`session new` return what would otherwise need a second call."""
import re

import pytest

from test_promotion import fails, ok, subject  # noqa: F401  (also sets the script path)
from test_specialist import valid

from ai_tutor import store

SESSION = "2026-12-26-1"
ROADMAP = """# Roadmap

1. `api-design` - target 3 - the interview asks for it
2. `caching` - target 4 - the job is about it

## Capstone
1. A booking service.
"""


def specialist(folder, area, rows):
    """A valid specialist whose concept table holds `rows` of (id, requires)."""
    table = "| id | meaning | requires |\n|----|---------|----------|\n"
    table += "".join("| %s | what it is | %s |\n" % row for row in rows)
    text = valid()
    start, end = text.index("## Concepts"), text.index("## Levels")
    text = text[:start] + "## Concepts\n" + table + "\n" + text[end:]
    text = re.sub(r"(?m)^area:.*$", "area: " + area, text)
    path = folder / "specialists"
    path.mkdir(exist_ok=True)
    (path / (area + ".md")).write_text(text, encoding="utf-8")


def roadmap(folder, text):
    (folder / "roadmap.md").write_bytes(text.encode("utf-8"))  # keeps CRLF


@pytest.fixture
def planned(subject):
    specialist(subject, "web", [("http-basics", "none"), ("api-design", "http-basics")])
    specialist(subject, "data", [("caching", "none")])
    roadmap(subject, ROADMAP)
    assert ok(subject, "session", "new")["session"] == SESSION
    return subject


def apply(folder, *args):
    return ok(folder, "roadmap", "apply", "--session", SESSION, *args)


def refused(folder, *args):
    return fails(folder, "roadmap", "apply", "--session", SESSION, *args)


def concepts(folder):
    return store.load(folder)["concepts"]


def test_adds_in_order_with_hidden_prerequisites(planned):
    done = apply(planned)
    assert done["added"] == ["http-basics", "api-design", "caching"]
    assert (done["already"], done["placed"], done["already_placed"]) == ([], [], [])
    assert done["problems"] == []
    assert done["status"] == ok(planned, "status")
    saved = concepts(planned)
    assert list(saved) == ["http-basics", "api-design", "caching"]
    assert [c["target"] for c in saved.values()] == [2, 3, 4]
    assert saved["http-basics"]["name"] == "Http basics"
    assert saved["api-design"]["requires"] == ["http-basics"]
    assert [c["specialist"] for c in saved.values()] == ["web", "web", "data"]


def test_a_prerequisite_listed_later_keeps_its_own_target(planned):
    roadmap(planned, "1. `api-design` - x\n2. `http-basics` - target 4 - y\n")
    assert apply(planned)["added"] == ["http-basics", "api-design"]
    assert concepts(planned)["http-basics"]["target"] == 4


def test_rerun_changes_nothing(planned):
    apply(planned, "--place", "caching=1", "--source", "review.md")
    before = (planned / "state.json").read_bytes()
    again = apply(planned, "--place", "caching=1", "--source", "review.md")
    assert again["added"] == [] and again["placed"] == []
    assert again["already"] == ["api-design", "caching"]
    assert again["already_placed"] == ["caching"]
    assert (planned / "state.json").read_bytes() == before


def test_a_changed_target_is_set(planned):
    apply(planned)
    roadmap(planned, "1. `caching` - target 2 - enough\n")
    done = apply(planned)
    assert done["already"] == ["caching"] and done["added"] == []
    assert concepts(planned)["caching"]["target"] == 2
    assert concepts(planned)["api-design"]["target"] == 3


@pytest.mark.parametrize("dash", ["-", "\u2013", "\u2014"])
def test_dashes_and_a_missing_target(planned, dash):
    roadmap(planned, "1. `caching` %s reason\n2. `api-design` %s target 2 %s why\n"
            % (dash, dash, dash))
    apply(planned)
    assert concepts(planned)["caching"]["target"] == 3
    assert concepts(planned)["api-design"]["target"] == 2


def test_crlf_and_a_byte_order_mark(planned):
    roadmap(planned, "\ufeff1. `caching` - target 1 - x\r\n2. `api-design`\r\n")
    path = planned / "specialists" / "data.md"
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes().replace(b"\n", b"\r\n"))
    assert apply(planned)["added"] == ["caching", "http-basics", "api-design"]
    assert concepts(planned)["caching"]["target"] == 1


@pytest.mark.parametrize(
    "line",
    [
        "2. caching - target 3 - no backticks",
        "2. `Caching` - target 3 - bad id",
        "2. `caching` target 3",
        "2. `caching` - target high - why",
        "2. `caching` - target 7 - why",
        "2. `caching` - (target 2) - why",
        "2. `caching` - **target 2** - why",
        "2. `caching` - _level 2_",
        "2. `caching` - target: 2",
        "2. `caching` - target 2.5 - why",
        "2. `caching` - level 7 - why",
    ],
)
def test_a_line_that_does_not_fit_is_named(planned, line):
    roadmap(planned, "1. `api-design` - fine\n%s\n" % line)
    error = refused(planned)
    assert "line 2" in error and line in error
    assert concepts(planned) == {}


@pytest.mark.parametrize(
    "text,word",
    [
        ("1. `caching` - x\n2. `caching` - y\n", "twice"),
        ("## Later\n1. `caching` - x\n", "no numbered"),
        ("1. `queues` - x\n", "queues"),
    ],
)
def test_refused_roadmaps(planned, text, word):
    roadmap(planned, text)
    assert word in refused(planned)


def test_no_roadmap_file(planned):
    (planned / "roadmap.md").unlink()
    assert "roadmap.md" in refused(planned)


def test_an_id_in_two_specialists(planned):
    specialist(planned, "other", [("caching", "none")])
    error = refused(planned)
    assert "caching" in error and "data" in error and "other" in error


def test_an_invalid_specialist_is_named(planned):
    (planned / "specialists" / "data.md").write_text("no", encoding="utf-8")
    assert "specialists/data.md" in refused(planned)


def test_a_late_error_changes_nothing(planned):
    roadmap(planned, "1. `caching` - x\n2. `queues` - y\n")
    assert "queues" in refused(planned)
    roadmap(planned, ROADMAP)
    # The concepts are added before the placement fails.
    refused(planned, "--place", "caching=3", "--source", "review.md")
    assert concepts(planned) == {}


def test_placing(planned):
    done = apply(planned, "--place", "http-basics=2", "caching=0",
                 "--source", "review.md")
    assert done["placed"] == [
        {"concept": "http-basics", "level": 2}, {"concept": "caching", "level": 0},
    ]
    saved = concepts(planned)
    assert (saved["http-basics"]["level"], saved["http-basics"]["due"]) == (2, "2026-12-28")
    assert saved["caching"]["level_session"] == SESSION
    assert done["status"]["concepts"]["http-basics"]["level"] == 2
    assert done["problems"] == []


@pytest.mark.parametrize(
    "args",
    [
        ("--place", "caching=1"),
        ("--place", "caching", "--source", "review.md"),
        ("--place", "caching=one", "--source", "review.md"),
        ("--place", "caching=1", "caching=2", "--source", "review.md"),
        ("--place", "queues=1", "--source", "review.md"),
        ("--place", "caching=1", "--source", "missing.md"),
        ("--place", "caching=1", "--source", "state.json"),
    ],
)
def test_refused_placements(planned, args):
    refused(planned, *args)


def test_placing_needs_the_latest_session(planned):
    ok(planned, "session", "new")
    assert "latest session" in refused(
        planned, "--place", "caching=1", "--source", "review.md"
    )


def test_session_new_returns_the_status(planned):
    result = ok(planned, "session", "new")
    assert result == {"session": "2026-12-26-2", "status": ok(planned, "status")}


def test_find_returns_the_version(planned):
    assert ok(planned, "find")["version"] == ok(planned, "version")["version"]


def test_a_later_area_is_added_by_running_it_again(planned):
    apply(planned, "--place", "caching=1", "--source", "review.md")
    before = concepts(planned)
    # Made when the learner reaches it, and it may list an id an earlier one has.
    specialist(planned, "queues", [("caching", "none"), ("delivery", "caching")])
    roadmap(planned, ROADMAP.replace(
        "\n## Capstone", "3. `delivery` - next area\n\n## Later areas\n- deployment\n\n## Capstone"
    ))
    done = apply(planned)
    assert done["added"] == ["delivery"]
    assert done["already"] == ["api-design", "caching"]
    saved = concepts(planned)
    assert {id: saved[id] for id in before} == before
    assert saved["delivery"]["specialist"] == "queues"


def test_an_existing_concept_whose_specialist_lost_it_is_refused(planned):
    apply(planned)
    specialist(planned, "data", [("sharding", "none")])
    assert "caching" in refused(planned)
    specialist(planned, "queues", [("caching", "none")])  # another area has it now
    assert "specialists/data.md" in refused(planned)


@pytest.mark.parametrize(
    "rest", ["target 2", "level 2", "Level 2: why", "target 2, why", "target 2- why",
             "level 2\u2014why", "target 2 extra why"],
)
def test_stated_target_forms(planned, rest):
    roadmap(planned, "1. `caching` - %s\n" % rest)
    apply(planned)
    assert concepts(planned)["caching"]["target"] == 2


@pytest.mark.parametrize(
    "rest", ["why - they are at level 2 now", "aim: target 2 later", "level up the basics",
             "level-triggered events"],
)
def test_words_in_the_reason_state_no_target(planned, rest):
    roadmap(planned, "1. `caching` - %s\n" % rest)
    apply(planned)
    assert concepts(planned)["caching"]["target"] == 3


def test_a_line_with_no_target_leaves_an_existing_target(planned):
    apply(planned)
    ok(planned, "concept", "set-target", "caching", "1")
    roadmap(planned, "1. `caching` - still wanted\n2. `api-design`\n")
    apply(planned)
    assert concepts(planned)["caching"]["target"] == 1
    assert concepts(planned)["api-design"]["target"] == 3


def test_placing_a_concept_the_roadmap_leaves_out(planned):
    specialist(planned, "data", [("caching", "none"), ("shards", "caching"), ("ttl", "none")])
    roadmap(planned, "1. `api-design`\n")
    args = ("--place", "shards=1", "--source", "review.md")
    done = apply(planned, *args)
    assert done["added"] == ["http-basics", "api-design", "caching", "shards"]
    assert done["placed"] == [{"concept": "shards", "level": 1}]
    saved = concepts(planned)
    assert (saved["shards"]["target"], saved["caching"]["target"]) == (3, 2)
    assert "ttl" not in saved
    again = apply(planned, *args)
    assert (again["added"], again["already_placed"]) == ([], ["shards"])


def test_stray_files_among_the_specialists_are_ignored(planned):
    for name in ("README.md", "data copy.md", "Notes.md"):
        (planned / "specialists" / name).write_text("notes", encoding="utf-8")
    done = apply(planned)
    assert done["ignored"] == ["Notes.md", "README.md", "data copy.md"]
    assert done["added"] == ["http-basics", "api-design", "caching"]


def test_an_unknown_session_is_refused_without_placing(planned):
    error = fails(planned, "roadmap", "apply", "--session", "2026-12-26-9")
    assert "2026-12-26-9" in error


def test_a_clash_says_which_file_to_edit(planned):
    specialist(planned, "other", [("caching", "none")])
    assert "specialists/other.md" in refused(planned)


def check(folder, area):
    return ok(folder, "specialist", "check", area)


def test_check_rejects_an_id_another_specialist_has(planned):
    assert check(planned, "data")["valid"]
    specialist(planned, "queues", [("caching", "none"), ("delivery", "none")])
    (planned / "specialists" / "README.md").write_text("`caching`", encoding="utf-8")
    result = check(planned, "queues")
    assert not result["valid"]
    (problem,) = result["problems"]
    assert "caching" in problem and "specialists/data.md" in problem
    assert check(planned, "web")["valid"]


def test_set_aside_and_plan_changes_are_left_out(planned):
    roadmap(planned, "1. `caching` - target 3 - core\n")
    apply(planned)
    before = concepts(planned)
    roadmap(planned, "1. `caching` - target 2 - core\n\n## Set aside\n"
            "1. `not-a-concept` - target 3 - postponed for time\n\n"
            "## Plan changes\n- Declined 2026-12-25: skip `caching` - shown twice\n")
    apply(planned)
    after = concepts(planned)
    assert after.keys() == before.keys()
    assert after["caching"]["target"] == 2
