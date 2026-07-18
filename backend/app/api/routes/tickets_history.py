from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.db import Conversation, Message, Ticket, User
from app.models.schemas import (
    ConversationDetail,
    ConversationOut,
    MessageOut,
    TicketCreateRequest,
    TicketOut,
)
from app.services.ticket_exporters import build_multi_format_ticket, push_github_issue

router = APIRouter(prefix="/api", tags=["tickets-history"])


@router.get("/history", response_model=list[ConversationOut])
def list_history(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ConversationOut]:
    rows = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    return [ConversationOut.model_validate(r) for r in rows]


@router.get("/history/{conversation_id}", response_model=ConversationDetail)
def get_history(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ConversationDetail:
    row = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = (
        db.query(Message)
        .filter(Message.conversation_id == row.id)
        .order_by(Message.created_at.asc())
        .all()
    )
    return ConversationDetail(
        **ConversationOut.model_validate(row).model_dump(),
        messages=[MessageOut.model_validate(m) for m in messages],
    )


@router.get("/tickets", response_model=list[TicketOut])
def list_tickets(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[TicketOut]:
    _ = user
    rows = db.query(Ticket).order_by(Ticket.created_at.desc()).limit(100).all()
    return [TicketOut.model_validate(r) for r in rows]


@router.post("/tickets", response_model=TicketOut)
async def create_ticket(
    payload: TicketCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> TicketOut:
    _ = user
    data = payload.payload.model_dump() if payload.payload else {}
    if payload.title:
        data["title"] = payload.title
    if payload.description:
        data["description"] = payload.description
    data["priority"] = payload.priority
    data["severity"] = payload.severity
    data["labels"] = payload.labels or data.get("labels") or ["support"]
    data = build_multi_format_ticket(data)

    external_url = None
    if payload.push_github or payload.target == "github":
        external_url = await push_github_issue(data)

    ticket = Ticket(
        conversation_id=payload.conversation_id,
        title=data.get("title") or "Support issue",
        priority=data.get("priority") or "Medium",
        severity=data.get("severity") or "Sev-3",
        labels=data.get("labels") or [],
        payload=data,
        target=payload.target,
        external_url=external_url,
        status="open",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return TicketOut.model_validate(ticket)
