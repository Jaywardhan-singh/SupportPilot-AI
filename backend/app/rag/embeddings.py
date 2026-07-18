from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings


@lru_cache
def _client():
    settings = get_settings()
    if not settings.google_api_key:
        return None
    import google.generativeai as genai

    genai.configure(api_key=settings.google_api_key)
    return genai


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed texts with Gemini; fall back to deterministic local vectors if no API key."""
    if not texts:
        return []
    settings = get_settings()
    client = _client()
    if client is None:
        return [_local_embed(t) for t in texts]

    vectors: list[list[float]] = []
    for text in texts:
        try:
            result = client.embed_content(
                model=settings.gemini_embedding_model,
                content=text[:8000],
                task_type="retrieval_document",
            )
            vectors.append(list(result["embedding"]))
        except Exception:
            vectors.append(_local_embed(text))
    return vectors


def embed_query(text: str) -> list[float]:
    settings = get_settings()
    client = _client()
    if client is None:
        return _local_embed(text)
    try:
        result = client.embed_content(
            model=settings.gemini_embedding_model,
            content=text[:8000],
            task_type="retrieval_query",
        )
        return list(result["embedding"])
    except Exception:
        return _local_embed(text)


def _local_embed(text: str, dim: int = 384) -> list[float]:
    """Simple bag-of-hash embedding for offline / demo mode."""
    vec = [0.0] * dim
    tokens = text.lower().split()
    if not tokens:
        return vec
    for tok in tokens:
        h = hash(tok) % dim
        vec[h] += 1.0
    norm = sum(v * v for v in vec) ** 0.5 or 1.0
    return [v / norm for v in vec]
