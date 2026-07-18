from __future__ import annotations

from app.rag.store import similarity_search


def retrieve(query: str, top_k: int = 5) -> list[dict]:
    return similarity_search(query, top_k=top_k)
