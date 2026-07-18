from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.db import Document
from app.rag.ingest import ingest_document
from pathlib import Path
import shutil


def seed_sample_knowledge() -> None:
    settings = get_settings()
    src = Path(__file__).resolve().parents[2] / "docs" / "sample-kb" / "checkout-api-troubleshooting.md"
    if not src.exists():
        return
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / "seed_checkout_api.md"
    shutil.copy(src, dest)

    db = SessionLocal()
    try:
        existing = db.query(Document).filter(Document.original_name == "checkout-api-troubleshooting.md").first()
        if existing:
            return
        doc = Document(
            filename=dest.name,
            original_name="checkout-api-troubleshooting.md",
            mime_type="text/markdown",
            size_bytes=dest.stat().st_size,
            category="knowledge",
            storage_path=str(dest),
            preview_text=src.read_text(encoding="utf-8")[:2000],
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        ingest_document(db, doc)
        print(f"Seeded knowledge doc {doc.id}")
    finally:
        db.close()


if __name__ == "__main__":
    from app.core.seed import init_db

    init_db()
    seed_sample_knowledge()
