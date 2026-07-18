from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.db import Document, User
from app.models.schemas import DocumentOut, SearchRequest, SearchResponse, SearchHit
from app.rag.ingest import ingest_document, reindex_all
from app.rag.retriever import retrieve
from app.services.upload import delete_document, save_upload

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("", response_model=list[DocumentOut])
def list_documents(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[DocumentOut]:
    _ = user
    docs = (
        db.query(Document)
        .filter(Document.category == "knowledge")
        .order_by(Document.created_at.desc())
        .all()
    )
    return [DocumentOut.model_validate(d) for d in docs]


@router.post("", response_model=DocumentOut)
async def upload_knowledge(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DocumentOut:
    _ = user
    doc = await save_upload(db, file, category_hint="knowledge", index_knowledge=True)
    return DocumentOut.model_validate(doc)


@router.post("/reindex")
def reindex(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    _ = user
    count = reindex_all(db)
    return {"reindexed": count}


@router.post("/search", response_model=SearchResponse)
def search_knowledge(
    payload: SearchRequest,
    user: User = Depends(get_current_user),
) -> SearchResponse:
    _ = user
    hits = retrieve(payload.query, top_k=payload.top_k)
    return SearchResponse(
        query=payload.query,
        hits=[SearchHit(**h) for h in hits],
    )


@router.get("/{doc_id}", response_model=DocumentOut)
def get_doc(
    doc_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DocumentOut:
    _ = user
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    return DocumentOut.model_validate(doc)


@router.delete("/{doc_id}")
def remove_doc(
    doc_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    _ = user
    delete_document(db, doc_id)
    return {"ok": True}


@router.post("/{doc_id}/reindex", response_model=DocumentOut)
def reindex_one(
    doc_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DocumentOut:
    _ = user
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    ingest_document(db, doc)
    return DocumentOut.model_validate(doc)
