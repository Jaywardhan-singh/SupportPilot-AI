from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.rate_limit import limiter
from app.models.db import User
from app.models.schemas import UploadResponse
from app.services.upload import save_upload

router = APIRouter(prefix="/api/upload", tags=["upload"])


@router.post("", response_model=UploadResponse)
@limiter.limit("40/minute")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    category: str | None = Form(default=None),
    index: bool = Form(default=False),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UploadResponse:
    _ = user
    doc = await save_upload(db, file, category_hint=category, index_knowledge=index)
    return UploadResponse(
        id=doc.id,
        filename=doc.original_name,
        category=doc.category,
        size_bytes=doc.size_bytes,
        indexed=doc.indexed,
        preview_text=doc.preview_text[:500],
    )
