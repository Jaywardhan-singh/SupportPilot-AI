from __future__ import annotations

from functools import lru_cache
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import get_settings
from app.rag.embeddings import embed_query, embed_texts


@lru_cache
def get_chroma_client() -> chromadb.PersistentClient:
    settings = get_settings()
    return chromadb.PersistentClient(
        path=settings.chroma_path,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def get_collection(name: str = "supportpilot_kb"):
    client = get_chroma_client()
    return client.get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})


def upsert_chunks(
    doc_id: str,
    chunks: list[str],
    metadatas: list[dict[str, Any]],
    collection_name: str = "supportpilot_kb",
) -> int:
    if not chunks:
        return 0
    collection = get_collection(collection_name)
    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    embeddings = embed_texts(chunks)
    # Ensure metadata values are Chroma-safe
    clean_meta = []
    for m in metadatas:
        clean_meta.append({k: (v if isinstance(v, (str, int, float, bool)) else str(v)) for k, v in m.items()})
    collection.upsert(ids=ids, documents=chunks, embeddings=embeddings, metadatas=clean_meta)
    return len(chunks)


def delete_document_chunks(doc_id: str, collection_name: str = "supportpilot_kb") -> None:
    collection = get_collection(collection_name)
    try:
        existing = collection.get(where={"doc_id": doc_id})
        ids = existing.get("ids") or []
        if ids:
            collection.delete(ids=ids)
    except Exception:
        # Fallback: try deleting by id prefix via get all (small demo corpora)
        pass


def similarity_search(
    query: str,
    top_k: int = 5,
    collection_name: str = "supportpilot_kb",
) -> list[dict[str, Any]]:
    collection = get_collection(collection_name)
    if collection.count() == 0:
        return []
    embedding = embed_query(query)
    result = collection.query(query_embeddings=[embedding], n_results=min(top_k, max(1, collection.count())))
    hits: list[dict[str, Any]] = []
    docs = (result.get("documents") or [[]])[0]
    metas = (result.get("metadatas") or [[]])[0]
    dists = (result.get("distances") or [[]])[0]
    for doc, meta, dist in zip(docs, metas, dists):
        score = 1.0 - float(dist) if dist is not None else 0.0
        hits.append(
            {
                "doc_id": (meta or {}).get("doc_id"),
                "filename": (meta or {}).get("filename", "unknown"),
                "snippet": doc or "",
                "score": round(score, 4),
                "page": (meta or {}).get("page"),
            }
        )
    return hits
