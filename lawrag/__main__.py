import argparse
import sys

from . import config


def cmd_documents(args):
    for doc in config.sources():
        print(f"{doc['type']:<9} {doc['title']}")


def cmd_chunks(args):
    from .chunks import split  # slow to import, so only when needed
    for doc in config.sources():
        if args.id in (None, doc["id"]):
            chunks = split(doc)
            print(f"{doc['id']:<36} {len(chunks):>3} chunks")
            for chunk in chunks if args.id else []:
                print(f"\n--- {chunk.number} · p. {chunk.page} · {chunk.section}\n{chunk.text}")


def build_parser():
    parser = argparse.ArgumentParser(prog="lawrag", description="Ask questions about a law firm's documents.")
    commands = parser.add_subparsers(dest="command", required=True)

    documents = commands.add_parser("documents", help="list the documents")
    documents.set_defaults(run=cmd_documents)

    chunks = commands.add_parser("chunks", help="show how the documents are cut up")
    chunks.add_argument("id", nargs="?", help="print every chunk of one document")
    chunks.set_defaults(run=cmd_chunks)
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
