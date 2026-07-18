from __future__ import annotations

import re
from pathlib import Path

from app.rag.parsers import parse_file


DOC_EXTS = {".pdf", ".docx", ".md", ".markdown", ".html", ".htm", ".txt"}


def load_document_text(path: str | Path, limit: int = 100_000) -> str:
    path = Path(path)
    if not path.exists():
        return ""
    try:
        if path.suffix.lower() in DOC_EXTS or path.suffix.lower() in {".log", ".csv", ".json"}:
            text = parse_file(path) if path.suffix.lower() in {".pdf", ".docx", ".html", ".htm", ".md", ".markdown"} else path.read_text(
                encoding="utf-8", errors="ignore"
            )
        else:
            text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return ""
    return (text or "")[:limit]


def find_term_in_text(text: str, query: str, *, window: int = 120, max_hits: int = 8) -> list[dict]:
    """Find query terms in document text and return surrounding snippets."""
    if not text.strip() or not query.strip():
        return []

    # Prefer quoted phrases, else extract likely keywords (skip stopwords)
    quoted = re.findall(r'"([^"]+)"|\'([^\']+)\'', query)
    terms = [a or b for a, b in quoted]
    if not terms:
        stop = {
            "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "from", "how",
            "find", "search", "word", "document", "resume", "file", "please", "want",
            "i", "me", "my", "it", "is", "are", "this", "that", "with",
        }
        # Keep tokens like R&D, C++, Node.js
        raw_tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9+&#./_-]{0,40}", query)
        terms = [t for t in raw_tokens if t.lower() not in stop and len(t) >= 2]

    hits: list[dict] = []
    lower_text = text.lower()
    for term in terms:
        pattern = re.escape(term)
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            start = max(0, match.start() - window)
            end = min(len(text), match.end() + window)
            snippet = text[start:end].replace("\n", " ").strip()
            hits.append(
                {
                    "term": term,
                    "snippet": ("…" if start > 0 else "") + snippet + ("…" if end < len(text) else ""),
                    "position": match.start(),
                }
            )
            if len(hits) >= max_hits:
                return hits
        # Also try normalized form without punctuation for R&D -> rnd / r and d
        if "&" in term or "/" in term:
            alt = re.sub(r"[&/]+", " ", term)
            if alt.lower() in lower_text and not any(h["term"] == term for h in hits):
                idx = lower_text.find(alt.lower())
                if idx >= 0:
                    start = max(0, idx - window)
                    end = min(len(text), idx + len(alt) + window)
                    hits.append(
                        {
                            "term": term,
                            "snippet": text[start:end].replace("\n", " ").strip(),
                            "position": idx,
                        }
                    )
    return hits[:max_hits]
