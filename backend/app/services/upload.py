from __future__ import annotations

import mimetypes
from pathlib import Path

import aiofiles
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import is_allowed_upload, new_storage_name
from app.models.db import Document

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
LOG_EXTS = {".log", ".txt", ".json", ".csv"}
KB_EXTS = {".pdf", ".docx", ".md", ".markdown", ".html", ".htm"}


def classify_upload(filename: str, category_hint: str | None = None) -> str:
    if category_hint:
        return category_hint
    ext = Path(filename).suffix.lower()
    if ext in IMAGE_EXTS:
        return "image"
    if ext in LOG_EXTS:
        return "log"
    if ext in KB_EXTS:
        return "knowledge"
    return "other"


async def save_upload(
    db: Session,
    file: UploadFile,
    category_hint: str | None = None,
    index_knowledge: bool = False,
) -> Document:
    settings = get_settings()
    original = file.filename or "upload.bin"
    if not is_allowed_upload(original, file.content_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed: {original}",
        )

    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds {settings.max_upload_mb}MB limit",
        )

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = new_storage_name(original)
    path = upload_dir / stored_name

    async with aiofiles.open(path, "wb") as f:
        await f.write(content)

    mime = file.content_type or mimetypes.guess_type(original)[0] or "application/octet-stream"
    category = classify_upload(original, category_hint)
    preview = ""
    try:
        if mime.startswith("text") or Path(original).suffix.lower() in {".log", ".md", ".json", ".csv", ".txt"}:
            preview = content.decode("utf-8", errors="ignore")[:2000]
    except Exception:
        preview = ""

    doc = Document(
        filename=stored_name,
        original_name=original,
        mime_type=mime,
        size_bytes=len(content),
        category=category,
        storage_path=str(path),
        preview_text=preview,
        indexed=False,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    if index_knowledge and category == "knowledge":
        from app.rag.ingest import ingest_document

        try:
            ingest_document(db, doc)
        except Exception as exc:  # noqa: BLE001
            doc.preview_text = (doc.preview_text or "") + f"\n[index warning: {exc}]"
            db.commit()
            db.refresh(doc)

    return doc


def get_document(db: Session, doc_id: str) -> Document:
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


def delete_document(db: Session, doc_id: str) -> None:
    doc = get_document(db, doc_id)
    try:
        from app.rag.store import delete_document_chunks

        delete_document_chunks(doc.id)
    except Exception:
        pass
    path = Path(doc.storage_path)
    if path.exists():
        path.unlink(missing_ok=True)
    db.delete(doc)
    db.commit()
