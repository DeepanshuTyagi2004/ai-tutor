#!/usr/bin/env python3
"""Command-line interface for AI Tutor. Prints JSON to standard output."""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # write nothing inside the installed plugin

from ai_tutor import store  # noqa: E402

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
