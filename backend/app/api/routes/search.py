from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.models.db import User
from app.models.schemas import SearchRequest, SearchResponse, SearchHit
from app.rag.retriever import retrieve

router = APIRouter(prefix="/api/search", tags=["search"])


@router.post("", response_model=SearchResponse)
def search(
    payload: SearchRequest,
    user: User = Depends(get_current_user),
) -> SearchResponse:
    _ = user
    hits = retrieve(payload.query, top_k=payload.top_k)
    return SearchResponse(query=payload.query, hits=[SearchHit(**h) for h in hits])
