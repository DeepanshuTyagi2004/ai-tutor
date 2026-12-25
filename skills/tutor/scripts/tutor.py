#!/usr/bin/env python3
"""Command-line interface for AI Tutor. Prints JSON to standard output."""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # write nothing inside the installed plugin

from ai_tutor import rules, store  # noqa: E402

VERSION = "0.1.0"


def version(args):
    return {"version": VERSION}


def init(args):
    folder = store.init_subject(Path(args.root), args.subject)
    return {
        "folder": str(folder),
        "subject": folder.name,
        "root_remembered": store.remember_root(folder.parent),
    }


def find(args):
    root = store.remembered_root()
    return {
        "subjects": [str(folder) for folder in store.find_subjects(Path.cwd())],
        "remembered_root": str(root) if root else None,
    }


def session_new(args):
    with store.edit(Path(args.folder)) as state:
        session = store.new_session(state, store.today())
    return {"session": session}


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
        )
        gap = rules.promotion_gap(state, args.concept)
    return {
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
    return {"concept": args.concept, "level": level, "used_evidence": used, "due": due}


def build_parser():
    in_subject = argparse.ArgumentParser(add_help=False)
    in_subject.add_argument("--folder", default=".", help="the subject folder")

    parser = argparse.ArgumentParser(prog="tutor.py")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("version", help="print the version").set_defaults(run=version)

    command = commands.add_parser("init", help="create a subject folder")
    command.add_argument("subject")
    command.add_argument("--root", required=True, help="an existing folder")
    command.set_defaults(run=init)

    commands.add_parser("find", help="find subject folders").set_defaults(run=find)

    session = commands.add_parser("session", help="manage sessions")
    actions = session.add_subparsers(dest="action", required=True)
    command = actions.add_parser("new", parents=[in_subject], help="start a session")
    command.set_defaults(run=session_new)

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
    command.set_defaults(run=concept_add)
    command = actions.add_parser(
        "set-target", parents=[in_subject], help="change a target level"
    )
    command.add_argument("concept")
    command.add_argument("target", type=int)
    command.set_defaults(run=concept_set_target)

    command = commands.add_parser(
        "place", parents=[in_subject], help="record a diagnostic placement"
    )
    command.add_argument("concept")
    command.add_argument("level", type=int)
    command.add_argument("--source", required=True, help="a file in the subject folder")
    command.add_argument("--session", required=True)
    command.set_defaults(run=place)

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
    command.set_defaults(run=evidence_add)

    command = commands.add_parser(
        "promote", parents=[in_subject], help="raise a level if it is earned"
    )
    command.add_argument("concept")
    command.add_argument("--session", required=True)
    command.set_defaults(run=promote)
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
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
