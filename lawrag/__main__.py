import argparse
import sys

from . import config


def cmd_documents(args):
    for doc in config.sources():
        print(f"{doc['type']:<9} {doc['title']}")


def build_parser():
    parser = argparse.ArgumentParser(prog="lawrag", description="Ask questions about a law firm's documents.")
    commands = parser.add_subparsers(dest="command", required=True)

    documents = commands.add_parser("documents", help="list the documents")
    documents.set_defaults(run=cmd_documents)
    return parser


def main():
    # Windows consoles often default to a codepage that can't print every document
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args()
    config.load()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
