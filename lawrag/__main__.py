import argparse
import sys

from . import config
from .errors import KNOWN_ERRORS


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


def cmd_ingest(args):
    from . import index
    from .chunks import split_all
    chunks = split_all()
    print(f"Indexing {len(chunks)} chunks. The first run also downloads the search models.")
    with index.connect() as client:
        index.build(client, chunks)
    print("Done.")


def cmd_search(args):
    from . import index, search
    with index.connect() as client:
        for rank, hit in enumerate(search.search(client, args.question), 1):
            chunk = hit.chunk
            print(f"{rank}. {chunk.title}, p. {chunk.page} · {chunk.section} ({hit.score:.3f})")
            print(f"   {chunk.text[:160]!r}")


def build_parser():
    parser = argparse.ArgumentParser(prog="lawrag", description="Ask questions about a law firm's documents.")
    commands = parser.add_subparsers(dest="command", required=True)

    documents = commands.add_parser("documents", help="list the documents")
    documents.set_defaults(run=cmd_documents)

    chunks = commands.add_parser("chunks", help="show how the documents are cut up")
    chunks.add_argument("id", nargs="?", help="print every chunk of one document")
    chunks.set_defaults(run=cmd_chunks)

    ingest = commands.add_parser("ingest", help="build the search index")
    ingest.set_defaults(run=cmd_ingest)

    search = commands.add_parser("search", help="show the passages found for a question, without Claude")
    search.add_argument("question")
    search.set_defaults(run=cmd_search)
    return parser


def main():
    # Windows consoles often default to a codepage that can't print every document
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args()
    config.load()
    try:
        return args.run(args)
    except KNOWN_ERRORS as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
