"""The search index: Qdrant, in a local folder unless QDRANT_URL is set."""
import os
import uuid
from contextlib import contextmanager
from functools import cache

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models

from . import config
from .chunks import Chunk
from .errors import IndexMissing

COLLECTION = "legal"
DENSE_MODEL = "BAAI/bge-base-en-v1.5"
FIELDS = ("doc_id", "title", "type", "number", "section", "page", "blocks")


@cache
def dense_model():
    return TextEmbedding(DENSE_MODEL, cache_dir=str(config.DATA / "models"))


@contextmanager
def connect():
    url = os.environ.get("QDRANT_URL", "").strip()
    try:
        client = QdrantClient(url=url) if url else QdrantClient(path=str(config.DATA / "index"))
    except RuntimeError as e:  # the local folder allows one process at a time
        raise IndexMissing("the index is open in another window, close that one first (is the web app running?)") from e
    try:
        yield client
    finally:
        client.close()


def point_id(chunk):
    """The same chunk always gets the same ID."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{chunk.doc_id}/{chunk.number}"))


def build(client, chunks):
    """Replace the whole index with these chunks."""
    texts = [chunk.search_text for chunk in chunks]
    dense = list(dense_model().embed(texts))
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        COLLECTION,
        vectors_config={"dense": models.VectorParams(size=len(dense[0]), distance=models.Distance.COSINE)},
    )
    client.upsert(COLLECTION, [
        models.PointStruct(
            id=point_id(chunk),
            vector={"dense": dense[i].tolist()},
            payload={name: getattr(chunk, name) for name in FIELDS},
        )
        for i, chunk in enumerate(chunks)
    ])


def to_chunk(point):
    return Chunk(**{name: point.payload[name] for name in FIELDS})
