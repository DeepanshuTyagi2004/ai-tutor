#!/usr/bin/env python3
"""Command-line interface for AI Tutor. Prints JSON to standard output."""
import argparse
import json

VERSION = "0.1.0"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tutor.py")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("version", help="print the version")
    parser.parse_args(argv)
    print(json.dumps({"version": VERSION}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
