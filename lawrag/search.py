"""Find the passages that best match a question."""
from dataclasses import dataclass

from .chunks import Chunk
from .errors import IndexMissing
from .index import COLLECTION, dense_model, to_chunk

KEEP = 8


@dataclass
class Hit:
    chunk: Chunk
    score: float


def search(client, question, keep=KEEP):
    if not client.collection_exists(COLLECTION):
        raise IndexMissing("nothing indexed yet, run: python -m lawrag ingest")
    vector = next(iter(dense_model().query_embed(question))).tolist()
    found = client.query_points(COLLECTION, query=vector, using="dense", limit=keep).points
    return [Hit(to_chunk(p), p.score) for p in found]
