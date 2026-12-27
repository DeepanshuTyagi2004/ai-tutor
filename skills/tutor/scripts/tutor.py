#!/usr/bin/env python3
"""Command-line interface for AI Tutor. Prints JSON to standard output."""
import argparse
import functools
import json
import os
import sys
import threading
from pathlib import Path

sys.dont_write_bytecode = True  # write nothing inside the installed plugin

from ai_tutor import course, pages, roadmap, rules, specialist, store  # noqa: E402

VERSION = "0.5.3"


def version(args):
    return {"version": VERSION}


def init(args):
    create = store.adopt_subject if args.adopt else store.init_subject
    folder = create(Path(args.root), args.subject)
    return {
        "folder": str(folder),
        "subject": folder.name,
        "root_remembered": store.remember_root(folder.parent),
    }


def find(args):
    root = store.remembered_root()
    found = store.find_subjects(Path.cwd())
    if root and not any(map(store.is_safe_path, found)):
        found += [f for f in store.find_subjects(root) if f not in found]
    return {
        "version": VERSION,
        "subjects": [str(f) for f in found if store.is_safe_path(f)],
        "unsafe": [str(f) for f in found if not store.is_safe_path(f)],
        "remembered_root": str(root) if root else None,
    }


def session_new(args):
    with store.edit(Path(args.folder)) as state:
        session = store.new_session(state, store.today(), Path(args.folder))
        status = rules.status(state, store.today())
    result = {"session": session, "status": status}
    note = course.home_note(Path(args.folder))
    if note:
        result["course_home"] = note
    return result


def _source(folder, source):
    """Check a source file and return it as stored: relative to the folder."""
    target = store.check_source(Path(folder), source)
    return target.relative_to(Path(folder).resolve()).as_posix()


def concept_add(args):
    with store.edit(Path(args.folder)) as state:
        rules.add_concept(
            state, args.concept, args.name, args.specialist, args.requires, args.target
        )
        added = state["concepts"][args.concept]
    return dict(added, concept=args.concept)


def concept_set_target(args):
    with store.edit(Path(args.folder)) as state:
        rules.set_target(state, args.concept, args.target)
        level = state["concepts"][args.concept]["level"]
    return {"concept": args.concept, "target": args.target, "level": level}


def place(args):
    with store.edit(Path(args.folder)) as state:
        source = _source(args.folder, args.source)
        rules.place(
            state, args.concept, args.level, source, args.session, store.today()
        )
        evidence = state["evidence"][-1]["id"]
        due = state["concepts"][args.concept]["due"]
    return {"concept": args.concept, "level": args.level, "evidence": evidence, "due": due}


def evidence_add(args):
    with store.edit(Path(args.folder)) as state:
        source = _source(args.folder, args.source)
        evidence = rules.add_evidence(
            state,
            args.concept,
            args.kind,
            args.result,
            source,
            args.session,
            store.today(),
            assisted=args.assisted,
            variant=args.variant,
            level=args.level,
        )
        gap = rules.promotion_gap(state, args.concept)
    brief = {} if args.level is None else {"level": args.level}
    return {
        **brief,
        "evidence": evidence,
        "concept": args.concept,
        "kind": args.kind,
        "result": args.result,
        "assisted": args.assisted,
        "variant": args.variant,
        "promotion_gap": gap,
    }


def promote(args):
    with store.edit(Path(args.folder)) as state:
        unused = [e for e in state["evidence"] if e["used_for_level"] is None]
        level = rules.promote(state, args.concept, args.session, store.today())
        used = [e["id"] for e in unused if e["used_for_level"] is not None]
        due = state["concepts"][args.concept]["due"]
        capstone = rules.capstone_offer(state)
    result = {"concept": args.concept, "level": level, "used_evidence": used, "due": due}
    if capstone and "read" in capstone:  # ready and not passed
        result["capstone"] = capstone
    return result


def capstone_set(args):
    with store.edit(Path(args.folder)) as state:
        rules.set_capstone(state, args.name, args.concepts, args.session)
        capstone = rules.capstone_status(state)
    return {"capstone": capstone}


def _same_file(folder, first, second):
    """True for one file, also under a spelling that differs, such as in case."""
    if first == second:
        return True
    try:
        return os.path.samefile(Path(folder) / first, Path(folder) / second)
    except (OSError, ValueError):  # such as a source that is gone
        return False


def capstone_record(args):
    with store.edit(Path(args.folder)) as state:
        source = _source(args.folder, args.source)
        attempt = rules.record_capstone(
            state, args.integration, args.defence, source, args.session,
            store.today(), assisted=args.assisted,
            same=functools.partial(_same_file, args.folder),
        )
    return attempt


def review(args):
    with store.edit(Path(args.folder)) as state:
        source = _source(args.folder, args.source)
        evidence = rules.review(
            state, args.concept, args.result, source, args.session, store.today()
        )
        concept = state["concepts"][args.concept]
    return {
        "concept": args.concept,
        "evidence": evidence,
        "result": args.result,
        "level": concept["level"],
        "review_step": concept["review_step"],
        "due": concept["due"],
    }


def status(args):
    return rules.status(store.load(Path(args.folder)), store.today())


def misconception(args):
    change = {
        "add": rules.add_misconception,
        "resolve": rules.resolve_misconception,
    }[args.action]
    with store.edit(Path(args.folder)) as state:
        change(state, args.concept, args.text)
        kept = state["concepts"][args.concept]["misconceptions"]
    return {"concept": args.concept, "misconceptions": kept}


def home(args):
    store.load(Path(args.folder))  # refuse a folder that is no subject
    return {}  # main() writes progress.js, as after a change


def _problems(folder, state):
    """Problems in the state, and in the sources its records name."""
    problems = rules.validate(state)
    named = [
        (rules.evidence_name(position, record), record)
        for position, record in enumerate(state["evidence"])
    ]
    capstone = state.get("capstone")
    attempts = capstone.get("attempts") if isinstance(capstone, dict) else None
    if isinstance(attempts, list):
        named += [("Capstone attempt %d" % n, a) for n, a in enumerate(attempts, 1)]
    for name, record in named:
        source = record.get("source") if isinstance(record, dict) else None
        if isinstance(source, str) and source.strip():
            try:
                store.check_source(folder, source)
            except store.TutorError as error:
                problems.append("%s: %s" % (name, error))
    return problems


def validate(args):
    folder = Path(args.folder)
    problems = _problems(folder, store.load(folder))  # read only
    return {"valid": not problems, "problems": problems}


def roadmap_apply(args):
    folder = Path(args.folder)
    levels = roadmap.parse_placements(args.place)
    if levels and args.source is None:
        raise store.TutorError("--place needs --source, the diagnostic file.")
    with store.edit(folder) as state:  # all or nothing
        rules.check_session(state, args.session)
        added, already, ignored = roadmap.add_concepts(state, folder, levels)
        placed, skipped = [], []
        if levels:
            placed, skipped = roadmap.place(
                state, levels, _source(folder, args.source), args.session,
                store.today(),
            )
    return {
        "added": added,
        "already": already,
        "placed": placed,
        "already_placed": skipped,
        "ignored": ignored,
        "problems": _problems(folder, state),
        "status": rules.status(state, store.today()),
    }


def specialist_check(args):
    path = store.specialist_path(Path(args.folder), args.area)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeError:
        raise store.TutorError("%s is not UTF-8 text." % path)
    problems, concepts = specialist.read(text, args.area)
    problems += roadmap.clashes(Path(args.folder), args.area, concepts)
    return {"area": args.area, "valid": not problems, "problems": problems}


def _standard_input():
    """Read UTF-8 from standard input, whatever the system locale says."""
    try:
        return sys.stdin.buffer.read().decode("utf-8-sig")
    except UnicodeError:
        raise store.TutorError("Standard input is not UTF-8 text.")


def _has_standard_input():
    """True if something was sent on standard input. It waits at most a second,
    because a client may leave the pipe open and send nothing."""
    found = []

    def read():
        try:
            found.append(os.read(0, 1))
        except OSError:
            pass

    if sys.stdin is None or sys.stdin.isatty():
        return False
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    reader.join(1.0)
    return bool(found and found[0])


def _text(args):
    """The text of --file, or else of standard input."""
    if args.file is None:
        return _standard_input()
    if _has_standard_input():
        raise store.TutorError("Give --file or standard input, not both.")
    try:
        return Path(args.file).read_text(encoding="utf-8-sig")
    except UnicodeError:
        raise store.TutorError("%s is not UTF-8 text." % args.file)


def points_add(args):
    return pages.add_points(Path(args.folder), _text(args))


def points_answer(args):
    version = pages.answer(Path(args.folder), args.lesson, args.id, _text(args))
    return {"lesson": args.lesson, "id": args.id, "answered_version": version}


def page_build(args):
    folder = Path(args.folder)
    page = pages.build(folder, args.lesson)
    return {
        "lesson": args.lesson,
        "page": str(page),
        "version": pages.page_version(folder, args.lesson),
    }


def build_parser():
    in_subject = argparse.ArgumentParser(add_help=False)
    in_subject.add_argument("--folder", default=".", help="the subject folder")

    parser = argparse.ArgumentParser(prog="tutor.py")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("version", help="print the version").set_defaults(run=version)

    command = commands.add_parser("init", help="create a subject folder")
    command.add_argument("subject")
    command.add_argument("--root", required=True, help="an existing folder")
    command.add_argument(
        "--adopt", action="store_true",
        help="add state.json to a subject started without Python",
    )
    command.set_defaults(run=init)

    commands.add_parser("find", help="find subject folders").set_defaults(run=find)

    session = commands.add_parser("session", help="manage sessions")
    actions = session.add_subparsers(dest="action", required=True)
    command = actions.add_parser("new", parents=[in_subject], help="start a session")
    command.set_defaults(run=session_new, changes=True)

    concept = commands.add_parser("concept", help="manage concepts")
    actions = concept.add_subparsers(dest="action", required=True)
    command = actions.add_parser("add", parents=[in_subject], help="add a concept")
    command.add_argument("concept", help="its id, such as http-basics")
    command.add_argument("--name", required=True)
    command.add_argument("--specialist", required=True)
    command.add_argument(
        "--requires", nargs="+", action="extend", default=[], metavar="ID"
    )
    command.add_argument("--target", type=int, default=rules.DEFAULT_TARGET)
    command.set_defaults(run=concept_add, changes=True)
    command = actions.add_parser(
        "set-target", parents=[in_subject], help="change a target level"
    )
    command.add_argument("concept")
    command.add_argument("target", type=int)
    command.set_defaults(run=concept_set_target, changes=True)

    roadmaps = commands.add_parser("roadmap", help="manage the roadmap")
    actions = roadmaps.add_subparsers(dest="action", required=True)
    command = actions.add_parser(
        "apply", parents=[in_subject], help="record roadmap.md and placements"
    )
    command.add_argument("--session", required=True)
    command.add_argument(
        "--place", nargs="+", action="extend", default=[], metavar="ID=LEVEL"
    )
    command.add_argument("--source", help="the diagnostic file, needed with --place")
    command.set_defaults(run=roadmap_apply, changes=True)

    command = commands.add_parser(
        "place", parents=[in_subject], help="record a diagnostic placement"
    )
    command.add_argument("concept")
    command.add_argument("level", type=int)
    command.add_argument("--source", required=True, help="a file in the subject folder")
    command.add_argument("--session", required=True)
    command.set_defaults(run=place, changes=True)

    evidence = commands.add_parser("evidence", help="manage evidence")
    actions = evidence.add_subparsers(dest="action", required=True)
    command = actions.add_parser("add", parents=[in_subject], help="record a result")
    command.add_argument("concept")
    command.add_argument("--kind", required=True, help=", ".join(rules.KINDS))
    command.add_argument("--result", required=True, help=", ".join(rules.RESULTS))
    command.add_argument("--source", required=True, help="a file in the subject folder")
    command.add_argument("--session", required=True)
    command.add_argument(
        "--assisted", action="store_true", help="a hint beyond the first was given"
    )
    command.add_argument(
        "--variant", action="store_true", help="the brief added new constraints"
    )
    command.add_argument(
        "--level", type=int,
        help="required for an assignment (2, 3 or 4, the level of its brief) "
        "and a test (1 to 4, the level tested); refused for other kinds",
    )
    command.set_defaults(run=evidence_add, changes=True)

    command = commands.add_parser(
        "promote", parents=[in_subject], help="raise a level if it is earned"
    )
    command.add_argument("concept")
    command.add_argument("--session", required=True)
    command.set_defaults(run=promote, changes=True)

    command = commands.add_parser(
        "review", parents=[in_subject], help="record the answer to a due review"
    )
    command.add_argument("concept")
    command.add_argument("--result", required=True, help=", ".join(rules.RESULTS))
    command.add_argument("--source", required=True, help="a file in the subject folder")
    command.add_argument("--session", required=True)
    command.set_defaults(run=review, changes=True)

    command = commands.add_parser(
        "status", parents=[in_subject], help="show levels and due reviews"
    )
    command.set_defaults(run=status)

    command = commands.add_parser(
        "home", parents=[in_subject], help="bring the course home's data up to date"
    )
    command.set_defaults(run=home, changes=True)

    misconceptions = commands.add_parser("misconception", help="manage misconceptions")
    actions = misconceptions.add_subparsers(dest="action", required=True)
    for action in ("add", "resolve"):
        command = actions.add_parser(
            action, parents=[in_subject], help="%s a misconception" % action
        )
        command.add_argument("concept")
        command.add_argument("text")
        command.set_defaults(run=misconception, changes=True)

    capstones = commands.add_parser("capstone", help="manage the capstone")
    actions = capstones.add_subparsers(dest="action", required=True)
    command = actions.add_parser(
        "set", parents=[in_subject], help="set a task that combines concepts"
    )
    command.add_argument("name")
    command.add_argument(
        "--concepts", nargs="+", action="extend", required=True, metavar="ID"
    )
    command.add_argument("--session", required=True)
    command.set_defaults(run=capstone_set, changes=True)
    command = actions.add_parser(
        "record", parents=[in_subject], help="record an attempt"
    )
    command.add_argument(
        "--integration", required=True, help=", ".join(rules.RESULTS)
    )
    command.add_argument("--defence", required=True, help=", ".join(rules.RESULTS))
    command.add_argument("--source", required=True, help="a file in the subject folder")
    command.add_argument("--session", required=True)
    command.add_argument(
        "--assisted", action="store_true", help="a hint beyond the first was given"
    )
    command.set_defaults(run=capstone_record, changes=True)

    specialists = commands.add_parser("specialist", help="manage specialists")
    actions = specialists.add_subparsers(dest="action", required=True)
    command = actions.add_parser(
        "check", parents=[in_subject], help="check that a specialist is complete"
    )
    command.add_argument("area", help="the file name in specialists/, without .md")
    command.set_defaults(run=specialist_check)

    points = commands.add_parser("points", help="manage a learner's points")
    actions = points.add_subparsers(dest="action", required=True)
    command = actions.add_parser(
        "add", parents=[in_subject], help="save a pasted block"
    )
    command.add_argument("--file", help="read it here, not from standard input")
    command.set_defaults(run=points_add)
    command = actions.add_parser(
        "answer", parents=[in_subject], help="reply to a point"
    )
    command.add_argument("--file", help="read the reply here, not from standard input")
    command.add_argument("lesson")
    command.add_argument("id")
    command.set_defaults(run=points_answer)

    page = commands.add_parser("page", help="manage study pages")
    actions = page.add_subparsers(dest="action", required=True)
    command = actions.add_parser(
        "build", parents=[in_subject], help="write a lesson's index.html"
    )
    command.add_argument("lesson")
    command.set_defaults(run=page_build)

    command = commands.add_parser(
        "validate", parents=[in_subject], help="check the saved state and sources"
    )
    command.set_defaults(run=validate)
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    args = build_parser().parse_args(argv)
    try:
        result = args.run(args)
    except (store.TutorError, OSError) as error:
        print("Error: %s" % error, file=sys.stderr)
        return 1
    except Exception as error:  # usually a hand-edited state.json
        print(
            "Error: unexpected %s: %s. If state.json was edited by hand, run "
            "`validate` to find the problem." % (type(error).__name__, error),
            file=sys.stderr,
        )
        return 1
    if getattr(args, "changes", False):  # the state is saved; the page's copy follows
        warning = course.update(Path(args.folder))
        if warning:
            result["progress_warning"] = warning
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
