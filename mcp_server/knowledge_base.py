import time
from dataclasses import dataclass

import chromadb
from chromadb.errors import NotFoundError

from .config import Settings
from .embedding import EmbeddingClient, EmbeddingError
from .passages import PassageFileError, content_version, load_passages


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


def _open_collection(client, name: str, model: str, version: str) -> chromadb.Collection:
    """Open or create the collection, refusing one made with another model or content."""
    model = model.lower()  # vendors spell the same model ID with different capitals
    try:
        collection = client.get_collection(name, embedding_function=None)
    except NotFoundError:
        collection = client.get_or_create_collection(
            name,
            embedding_function=None,  # vectors are always computed by EmbeddingClient
            metadata={"embedding_model": model, "content_version": version},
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
    if (collection.metadata or {}).get("content_version") != version:
        raise KnowledgeBaseError(
            f"Collection {name!r} holds a different version of the knowledge base. Unset "
            "CHROMA_COLLECTION, or set it to a new name, to load the current one."
        )
    return collection


def _load_missing(
    collection: chromadb.Collection, emb: EmbeddingClient, passages: list[dict]
) -> None:
    """Embed the passages that are not stored yet, saving after each batch.

    An interrupted load raises, so the server never starts on part of the
    knowledge base, and the next start pays only for what is still missing.
    """
    stored = set(collection.get(include=[])["ids"])
    missing = [p for p in passages if p["id"] not in stored]
    if not missing:
        print(f"Collection {collection.name!r} is complete ({len(passages)} passages)", flush=True)
        return
    done = len(passages) - len(missing)
    print(f"Loading {len(missing)} passages into {collection.name!r}...", flush=True)
    for start in range(0, len(missing), emb.batch_size):
        batch = missing[start : start + emb.batch_size]
        try:
            vectors = emb.embed_documents([p["text"] for p in batch])
        except EmbeddingError as e:
            raise KnowledgeBaseError(
                f"Knowledge base load stopped at {done} of {len(passages)} passages. "
                f"Start again to continue from there. {e}"
            ) from None
        collection.upsert(
            ids=[p["id"] for p in batch],
            documents=[p["text"] for p in batch],
            metadatas=[{k: v for k, v in p.items() if k != "text"} for p in batch],
            embeddings=vectors,
        )
        done += len(batch)
        print(f"  {done}/{len(passages)} passages", flush=True)


def init_knowledge_base(
    settings: Settings, collection_name: str | None = None
) -> KnowledgeBase:
    emb = EmbeddingClient(settings.embedding_endpoint(), settings.embedding_batch_size)
    try:
        passages = load_passages(settings.kb_path)
    except PassageFileError as e:
        raise KnowledgeBaseError(str(e)) from None
    version = content_version(passages)
    client = _connect_chroma(settings)
    name = collection_name or settings.collection_name(version)
    collection = _open_collection(client, name, emb.model, version)
    _load_missing(collection, emb, passages)
    return KnowledgeBase(collection=collection, emb=emb)
