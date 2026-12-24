import json
import os
import time
from dataclasses import dataclass

import chromadb
from chromadb.errors import NotFoundError

from .config import Settings
from .embedding import EmbeddingClient, EmbeddingError


class KnowledgeBaseError(RuntimeError):
    """The knowledge base cannot be used as it is."""


@dataclass
class KnowledgeBase:
    collection: chromadb.Collection
    emb: EmbeddingClient

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        embedding = self.emb.embed_query(query)
        results = self.collection.query(query_embeddings=[embedding], n_results=top_k)
        out = []
        for i in range(len(results["ids"][0])):
            item = results["metadatas"][0][i].copy()
            item["text"] = results["documents"][0][i]
            distances = results.get("distances")
            item["score"] = float(distances[0][i]) if distances else 0.0
            out.append(item)
        return out


def _load_jsonl(path: str) -> tuple[list[str], list[dict]]:
    texts: list[str] = []
    meta: list[dict] = []
    if not os.path.exists(path):
        return texts, meta
    with open(path, encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            texts.append(item["text"])
            meta.append({k: v for k, v in item.items() if k != "text"})
    return texts, meta


def _connect_chroma(settings: Settings) -> chromadb.HttpClient:
    for attempt in range(1, 11):
        try:
            client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
            client.heartbeat()
            return client
        except Exception:
            print(f"Waiting for ChromaDB... ({attempt}/10)", flush=True)
            time.sleep(2)
    raise ConnectionError(
        f"Could not connect to ChromaDB at {settings.chroma_host}:{settings.chroma_port}"
    )


def _open_collection(client, name: str, model: str) -> chromadb.Collection:
    """Open or create the collection, refusing one filled by a different model."""
    model = model.lower()  # vendors spell the same model ID with different capitals
    try:
        collection = client.get_collection(name, embedding_function=None)
    except NotFoundError:
        collection = client.get_or_create_collection(
            name,
            embedding_function=None,  # vectors are always computed by EmbeddingClient
            metadata={"embedding_model": model},
            # Ignores vector length, which not every vendor normalises.
            configuration={"hnsw": {"space": "cosine"}},
        )
    made_with = (collection.metadata or {}).get("embedding_model")
    if made_with != model:
        raise KnowledgeBaseError(
            f"Collection {name!r} was made with embedding model {made_with or 'unknown'!r}, "
            f"but EMBEDDING_MODEL is {model!r}. Unset CHROMA_COLLECTION, or set it to a "
            "new name, to load the knowledge base again for this model."
        )
    return collection


def _load_missing(
    collection: chromadb.Collection, emb: EmbeddingClient, texts: list[str], meta: list[dict]
) -> None:
    """Embed the passages that are not stored yet, saving after each batch.

    An interrupted load raises, so the server never starts on part of the
    knowledge base, and the next start pays only for what is still missing.
    """
    stored = set(collection.get(include=[])["ids"])
    missing = [i for i in range(len(texts)) if f"id_{i}" not in stored]
    if not missing:
        print(f"Collection {collection.name!r} is complete ({len(texts)} passages)", flush=True)
        return
    done = len(texts) - len(missing)
    print(f"Loading {len(missing)} passages into {collection.name!r}...", flush=True)
    for start in range(0, len(missing), emb.batch_size):
        batch = missing[start : start + emb.batch_size]
        try:
            vectors = emb.embed_documents([texts[i] for i in batch])
        except EmbeddingError as e:
            raise KnowledgeBaseError(
                f"Knowledge base load stopped at {done} of {len(texts)} passages. "
                f"Start again to continue from there. {e}"
            ) from None
        collection.upsert(
            ids=[f"id_{i}" for i in batch],
            documents=[texts[i] for i in batch],
            metadatas=[meta[i] for i in batch],
            embeddings=vectors,
        )
        done += len(batch)
        print(f"  {done}/{len(texts)} passages", flush=True)


def init_knowledge_base(
    settings: Settings, collection_name: str | None = None
) -> KnowledgeBase:
    emb = EmbeddingClient(settings.embedding_endpoint(), settings.embedding_batch_size)
    client = _connect_chroma(settings)
    collection = _open_collection(client, collection_name or settings.collection_name, emb.model)
    texts, meta = _load_jsonl(settings.kb_path)
    _load_missing(collection, emb, texts, meta)
    return KnowledgeBase(collection=collection, emb=emb)
