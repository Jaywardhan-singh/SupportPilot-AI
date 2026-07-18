from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Chunk:
    text: str
    index: int
    metadata: dict


def chunk_text(
    text: str,
    *,
    chunk_size: int = 1200,
    overlap: int = 200,
    metadata: dict | None = None,
) -> list[Chunk]:
    meta = metadata or {}
    cleaned = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    if not cleaned:
        return []

    chunks: list[Chunk] = []
    start = 0
    idx = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            # Prefer breaking on paragraph/sentence
            window = cleaned[start:end]
            br = max(window.rfind("\n\n"), window.rfind(". "), window.rfind("\n"))
            if br > chunk_size * 0.4:
                end = start + br + 1
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(Chunk(text=piece, index=idx, metadata={**meta, "chunk_index": idx}))
            idx += 1
        if end >= len(cleaned):
            break
        start = max(0, end - overlap)
    return chunks
