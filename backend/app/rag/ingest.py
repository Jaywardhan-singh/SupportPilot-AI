from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.db import Document
from app.rag.chunker import chunk_text
from app.rag.parsers import parse_file
from app.rag.store import delete_document_chunks, upsert_chunks


def ingest_document(db: Session, doc: Document) -> Document:
    text = parse_file(doc.storage_path)
    if not text.strip():
        doc.indexed = False
        doc.chunk_count = 0
        db.commit()
        db.refresh(doc)
        return doc

    delete_document_chunks(doc.id)
    chunks = chunk_text(
        text,
        metadata={
            "doc_id": doc.id,
            "filename": doc.original_name,
            "mime": doc.mime_type,
        },
    )
    count = upsert_chunks(
        doc.id,
        [c.text for c in chunks],
        [
            {
                "doc_id": doc.id,
                "filename": doc.original_name,
                "mime": doc.mime_type,
                "chunk_index": c.index,
            }
            for c in chunks
        ],
    )
    doc.chunk_count = count
    doc.indexed = count > 0
    doc.preview_text = text[:2000]
    doc.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(doc)
    return doc


def reindex_all(db: Session) -> int:
    docs = db.query(Document).filter(Document.category == "knowledge").all()
    n = 0
    for doc in docs:
        ingest_document(db, doc)
        n += 1
    return n
