import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.rate_limit import limiter
from app.models.db import User
from app.models.schemas import ChatRequest, ChatResponse
from app.services.chat import run_chat

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
@limiter.limit("30/minute")
def chat(
    request: Request,
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatResponse:
    try:
        return run_chat(db, user, payload)
    except Exception as exc:  # noqa: BLE001
        # Never surface raw Gemini/network failures as opaque browser "Failed to fetch"
        msg = str(exc)
        friendly = (
            "Gemini API quota exceeded. Document keyword search still works offline — "
            "attach a resume/PDF and ask for a term like R&D."
            if ("429" in msg or "quota" in msg.lower())
            else "Chat temporarily unavailable. Retry in a moment, or search an uploaded document for a keyword."
        )
        return ChatResponse(
            conversation_id=payload.conversation_id or "offline",
            message_id="offline",
            issue_summary=payload.message[:200],
            detected_errors=[msg[:200]],
            likely_root_cause="Service recovered with a safe fallback response.",
            confidence=0.2,
            suggested_fixes=[],
            commands=[],
            documentation_sources=[],
            next_steps=["Retry", "Attach a document and ask for a specific keyword"],
            follow_up_questions=[],
            customer_reply=friendly,
            agent_trace=[{"agent": "supervisor", "detail": f"route fallback: {msg[:160]}"}],
            markdown=f"## Temporary issue\n\n{friendly}",
        )


@router.post("/stream")
@limiter.limit("30/minute")
async def chat_stream(
    request: Request,
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    queue: list[dict] = []

    def on_event(event: str, data: dict) -> None:
        queue.append({"event": event, "data": data})

    def event_generator() -> AsyncIterator[str]:
        # Run sync graph; emit buffered agent events then final
        result = run_chat(db, user, payload, on_event=on_event)
        for item in queue:
            yield f"event: {item['event']}\ndata: {json.dumps(item['data'])}\n\n"
        yield f"event: result\ndata: {result.model_dump_json()}\n\n"
        yield "event: done\ndata: {}\n\n"

    async def async_gen() -> AsyncIterator[str]:
        for chunk in event_generator():
            yield chunk

    return StreamingResponse(async_gen(), media_type="text/event-stream")
