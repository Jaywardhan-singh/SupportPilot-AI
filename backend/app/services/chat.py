from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from sqlalchemy.orm import Session

from app.agents.graph import run_support_graph
from app.models.db import Conversation, Document, Message, Ticket, User
from app.models.schemas import ChatRequest, ChatResponse, Citation
from app.rag.retriever import retrieve
from app.services.analytics import record_event
from app.services.document_search import find_term_in_text, load_document_text
from app.services.ticket_exporters import build_multi_format_ticket


def _load_attachments(
    db: Session, attachment_ids: list[str]
) -> tuple[str, bytes | None, str, bool, bool, list[dict[str, Any]]]:
    text_parts: list[str] = []
    image_bytes: bytes | None = None
    image_mime = "image/png"
    has_logs = False
    has_images = False
    docs_meta: list[dict[str, Any]] = []

    for doc_id in attachment_ids:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            continue
        path = Path(doc.storage_path)
        if not path.exists():
            continue

        if doc.category == "image" or (doc.mime_type or "").startswith("image/"):
            has_images = True
            if image_bytes is None:
                image_bytes = path.read_bytes()
                image_mime = doc.mime_type or "image/png"
            docs_meta.append(
                {
                    "id": doc.id,
                    "filename": doc.original_name,
                    "category": "image",
                    "text": "",
                }
            )
            continue

        text = load_document_text(path)
        # Always register knowledge/docs even if text extract failed (scanned PDF, etc.)
        is_doc = doc.category in {"knowledge", "other"} or path.suffix.lower() in {
            ".pdf",
            ".docx",
            ".md",
            ".markdown",
            ".html",
            ".htm",
            ".txt",
        }
        is_log = doc.category == "log" or path.suffix.lower() in {".log", ".csv", ".json"}
        if not text.strip() and not is_doc and not is_log:
            continue

        label = "LOG" if is_log and not is_doc else "DOCUMENT"
        if text.strip():
            text_parts.append(f"===== {label}: {doc.original_name} =====\n{text}")
        docs_meta.append(
            {
                "id": doc.id,
                "filename": doc.original_name,
                "category": doc.category,
                "text": text,
            }
        )
        if is_log and text.strip():
            has_logs = True

    return "\n\n".join(text_parts), image_bytes, image_mime, has_logs, has_images, docs_meta


def _document_answer(message: str, docs_meta: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not docs_meta:
        return None

    all_hits: list[dict[str, Any]] = []
    citations: list[Citation] = []
    for doc in docs_meta:
        hits = find_term_in_text(doc["text"], message)
        for hit in hits:
            all_hits.append({**hit, "filename": doc["filename"]})
            citations.append(
                Citation(
                    doc_id=doc["id"],
                    filename=doc["filename"],
                    snippet=hit["snippet"],
                    score=1.0,
                )
            )

    if not any((d.get("text") or "").strip() for d in docs_meta):
        names = ", ".join(d["filename"] for d in docs_meta)
        return {
            "issue_summary": f"Could not extract text from: {names}",
            "likely_root_cause": "Uploaded file appears scanned/image-only or uses an unsupported encoding.",
            "confidence": 0.35,
            "detected_errors": ["empty_document_text"],
            "suggested_fixes": [
                {
                    "title": "Re-upload as text-based PDF or DOCX",
                    "description": "Export the resume as a text PDF/DOCX (not a scanned image), or paste the relevant section.",
                    "confidence": 0.8,
                    "commands": [],
                }
            ],
            "commands": [],
            "documentation_sources": [],
            "next_steps": ["Re-upload a text PDF/DOCX", "Or paste the paragraph containing R&D"],
            "follow_up_questions": [],
            "customer_reply": (
                f"I received `{names}`, but could not extract searchable text "
                "(common with scanned/image PDFs). Please re-upload a text-based PDF/DOCX or paste the section."
            ),
            "markdown": f"## Document search\n\nNo extractable text in `{docs_meta[0]['filename']}`.",
            "agent_trace": [{"agent": "document_search", "detail": "empty extractable text"}],
            "rca": None,
            "ticket": None,
        }

    if not all_hits:
        # Still acknowledge the uploaded document content for general questions
        preview = (docs_meta[0].get("text") or "")[:500].replace("\n", " ")
        return {
            "issue_summary": f"Reviewed attached document(s): {', '.join(d['filename'] for d in docs_meta)}",
            "likely_root_cause": "No exact keyword match found for the requested term in the uploaded file(s).",
            "confidence": 0.55,
            "detected_errors": [],
            "suggested_fixes": [
                {
                    "title": "Refine the search term",
                    "description": "Try a shorter keyword (e.g. R&D) or quote the exact phrase.",
                    "confidence": 0.7,
                    "commands": [],
                }
            ],
            "commands": [],
            "documentation_sources": [
                {
                    "doc_id": docs_meta[0]["id"],
                    "filename": docs_meta[0]["filename"],
                    "snippet": preview or "(no preview)",
                    "score": 0.4,
                }
            ],
            "next_steps": ["Confirm the exact spelling of the term", "Re-upload as PDF/DOCX/TXT if parsing failed"],
            "follow_up_questions": ["What exact word or phrase should I search for?"],
            "customer_reply": (
                f"I read your uploaded file(s) ({', '.join(d['filename'] for d in docs_meta)}), "
                "but I could not find an exact match for that term. "
                "Share the exact keyword (for example: R&D) and I will search again."
            ),
            "markdown": (
                f"## Document search\n\nNo exact matches found in `{docs_meta[0]['filename']}`.\n\n"
                f"Preview:\n> {preview}…"
            ),
            "agent_trace": [{"agent": "document_search", "detail": "parsed attachments; no keyword hits"}],
            "rca": None,
            "ticket": None,
        }

    lines = [f"- **{h['term']}** in `{h['filename']}`: {h['snippet']}" for h in all_hits[:6]]
    terms = sorted({h["term"] for h in all_hits})
    reply = (
        f"I found **{len(all_hits)}** match(es) for {', '.join(terms)} in your uploaded document(s):\n\n"
        + "\n".join(f"• {h['snippet']}" for h in all_hits[:5])
    )
    return {
        "issue_summary": f"Keyword search in uploaded document(s) for: {', '.join(terms)}",
        "likely_root_cause": f"Located requested term(s) in {', '.join(sorted({h['filename'] for h in all_hits}))}.",
        "confidence": 0.9,
        "detected_errors": [],
        "suggested_fixes": [
            {
                "title": "Use the matched excerpt",
                "description": "Copy the highlighted snippet from the document context below.",
                "confidence": 0.85,
                "commands": [],
            }
        ],
        "commands": [],
        "documentation_sources": [c.model_dump() if hasattr(c, "model_dump") else c for c in citations[:8]],
        "next_steps": ["Open the source document at the matched section"],
        "follow_up_questions": [],
        "customer_reply": reply,
        "markdown": "## Document search results\n\n" + "\n".join(lines),
        "agent_trace": [{"agent": "document_search", "detail": f"{len(all_hits)} hits"}],
        "rca": None,
        "ticket": None,
    }


def _to_chat_response(conversation_id: str, message_id: str, final: dict[str, Any]) -> ChatResponse:
    return ChatResponse(
        conversation_id=conversation_id,
        message_id=message_id,
        issue_summary=final.get("issue_summary") or "",
        detected_errors=final.get("detected_errors") or [],
        likely_root_cause=final.get("likely_root_cause") or "",
        confidence=float(final.get("confidence") or 0),
        suggested_fixes=final.get("suggested_fixes") or [],
        commands=final.get("commands") or [],
        documentation_sources=final.get("documentation_sources") or [],
        next_steps=final.get("next_steps") or [],
        follow_up_questions=final.get("follow_up_questions") or [],
        rca=final.get("rca"),
        ticket=final.get("ticket"),
        customer_reply=final.get("customer_reply") or "",
        agent_trace=final.get("agent_trace") or [],
        markdown=final.get("markdown") or "",
    )


def _persist_and_respond(
    db: Session,
    conversation: Conversation,
    final: dict[str, Any],
    started: float,
    *,
    module: str = "general",
    error_class: str = "document_lookup",
) -> ChatResponse:
    assistant = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=final.get("markdown") or final.get("customer_reply") or "",
        structured=final,
    )
    db.add(assistant)
    conversation.updated_at = datetime.now(timezone.utc)
    conversation.title = (final.get("issue_summary") or conversation.title)[:80]
    db.commit()
    db.refresh(assistant)
    record_event(
        db,
        "chat_resolved",
        module=module,
        error_class=error_class,
        resolution_ms=int((time.perf_counter() - started) * 1000),
        confidence=float(final.get("confidence") or 0),
        meta={"conversation_id": conversation.id},
    )
    return _to_chat_response(conversation.id, assistant.id, final)


def run_chat(
    db: Session,
    user: User,
    payload: ChatRequest,
    on_event: Callable[[str, dict], None] | None = None,
) -> ChatResponse:
    started = time.perf_counter()

    if payload.conversation_id:
        conversation = (
            db.query(Conversation)
            .filter(Conversation.id == payload.conversation_id, Conversation.user_id == user.id)
            .first()
        )
        if not conversation:
            conversation = Conversation(user_id=user.id, title=payload.message[:80])
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
    else:
        conversation = Conversation(user_id=user.id, title=payload.message[:80] or "New conversation")
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    user_msg = Message(
        conversation_id=conversation.id,
        role="user",
        content=payload.message,
        attachment_ids=payload.attachment_ids,
    )
    db.add(user_msg)
    db.commit()

    history = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc())
        .all()
    )
    conversation_text = "\n".join(f"{m.role}: {m.content}" for m in history[-12:])

    # Include THIS turn's attachments only. Reuse prior uploads only when the user
    # sent no new files (follow-up about the previous attach).
    current_ids = list(payload.attachment_ids or [])
    if current_ids:
        attachment_ids = current_ids
    else:
        attachment_ids = []
        for m in reversed(history[:-1] if history else []):  # exclude the message we just added
            if m.role == "user" and m.attachment_ids:
                attachment_ids = list(m.attachment_ids)
                break

    log_text, image_bytes, image_mime, has_logs, has_images, docs_meta = _load_attachments(db, attachment_ids)
    text_docs = [d for d in docs_meta if d.get("category") != "image" and (d.get("text") or "").strip()]
    has_text_attachments = bool(text_docs)

    # Fast path FIRST: keyword/document Q&A over uploaded resume/PDF (no Gemini required)
    # Do not run this when the turn is screenshot-focused.
    msg_l = payload.message.lower()
    searchish = any(
        k in msg_l
        for k in [
            "find",
            "search",
            "where",
            "word",
            "mention",
            "look for",
            "r&d",
            "locate",
            "from the document",
            "in the document",
            "in my resume",
            "in the resume",
            "in the file",
            "from my",
        ]
    )
    if text_docs and not has_images and (searchish or len(payload.message.split()) <= 16):
        doc_final = _document_answer(payload.message, text_docs)
        if doc_final:
            return _persist_and_respond(db, conversation, doc_final, started, module="document_search")

    # Image-only / screenshot turns: never pollute with unrelated Chroma resumes
    if has_images and not has_text_attachments:
        has_docs = False
    else:
        try:
            has_docs = bool(docs_meta) or (
                bool(text_docs) and bool(retrieve(payload.message, top_k=1))
            )
            # Vague questions without attachments should not dump random KB hits
            if not docs_meta and not has_logs and len(payload.message.split()) <= 6:
                has_docs = False
        except Exception:
            has_docs = bool(docs_meta)

    state: dict[str, Any] = {
        "message": payload.message,
        "conversation": conversation_text,
        "tone": payload.tone,
        "generate_ticket": payload.generate_ticket,
        "generate_rca": payload.generate_rca,
        "has_logs": has_logs,
        "has_images": has_images,
        "has_docs": has_docs,
        "has_text_attachments": has_text_attachments,
        "log_text": log_text,
        "image_bytes": image_bytes,
        "image_mime": image_mime,
        "attachment_names": [d["filename"] for d in docs_meta],
        "agent_trace": [],
    }

    try:
        result_state = run_support_graph(state, on_event=on_event)
        final = result_state.get("final") or {}
    except Exception as exc:  # noqa: BLE001
        final = {
            "issue_summary": payload.message[:200],
            "likely_root_cause": "Investigation completed with limited AI model availability.",
            "confidence": 0.4,
            "detected_errors": [str(exc)[:200]],
            "suggested_fixes": [],
            "commands": [],
            "documentation_sources": [],
            "next_steps": ["Retry in a minute", "Attach logs/docs if not already provided"],
            "follow_up_questions": [],
            "customer_reply": (
                "I hit a temporary model/API limit while investigating. "
                "Your message was saved — please retry shortly, or ask me to search an uploaded document for a specific keyword."
            ),
            "markdown": f"## Temporary issue\n\n{exc}",
            "agent_trace": [{"agent": "supervisor", "detail": f"fallback after error: {exc}"}],
            "rca": None,
            "ticket": None,
        }

    # Enrich with attachment keyword hits only for text docs on this turn (never mix old resumes into screenshots)
    if has_text_attachments and text_docs and not has_images and not (final.get("documentation_sources") or []):
        enrichment = _document_answer(payload.message, text_docs)
        if enrichment and enrichment.get("documentation_sources"):
            final["documentation_sources"] = enrichment["documentation_sources"]
            if enrichment.get("confidence", 0) >= 0.8:
                final = {**final, **enrichment}

    # Prefer vision summary over empty KB citations for screenshot turns
    if has_images and not has_text_attachments:
        final["documentation_sources"] = []
        names = ", ".join(d["filename"] for d in docs_meta) or "screenshot"
        final.setdefault("agent_trace", []).append(
            {"agent": "attachments", "detail": f"this turn only: {names}"}
        )

    assistant = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=final.get("markdown") or final.get("customer_reply") or final.get("issue_summary") or "",
        structured=final,
    )
    db.add(assistant)
    conversation.updated_at = datetime.now(timezone.utc)
    conversation.title = (final.get("issue_summary") or conversation.title)[:80]
    db.commit()
    db.refresh(assistant)

    ticket_id = None
    if final.get("ticket"):
        ticket_payload = build_multi_format_ticket(final["ticket"])
        ticket = Ticket(
            conversation_id=conversation.id,
            title=ticket_payload.get("title") or "Support issue",
            priority=ticket_payload.get("priority") or "Medium",
            severity=ticket_payload.get("severity") or "Sev-3",
            labels=ticket_payload.get("labels") or [],
            payload=ticket_payload,
            target="jira",
            status="open",
        )
        db.add(ticket)
        db.commit()
        ticket_id = ticket.id
        final["ticket"] = ticket_payload

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    error_class = (final.get("detected_errors") or ["general"])[0][:120]
    record_event(
        db,
        "chat_resolved",
        module=_guess_module(payload.message),
        error_class=error_class,
        resolution_ms=elapsed_ms,
        confidence=float(final.get("confidence") or 0),
        meta={"conversation_id": conversation.id, "ticket_id": ticket_id},
    )

    return ChatResponse(
        conversation_id=conversation.id,
        message_id=assistant.id,
        issue_summary=final.get("issue_summary") or "",
        detected_errors=final.get("detected_errors") or [],
        likely_root_cause=final.get("likely_root_cause") or "",
        confidence=float(final.get("confidence") or 0),
        suggested_fixes=final.get("suggested_fixes") or [],
        commands=final.get("commands") or [],
        documentation_sources=final.get("documentation_sources") or [],
        next_steps=final.get("next_steps") or [],
        follow_up_questions=final.get("follow_up_questions") or [],
        rca=final.get("rca"),
        ticket=final.get("ticket"),
        customer_reply=final.get("customer_reply") or "",
        agent_trace=final.get("agent_trace") or [],
        markdown=final.get("markdown") or "",
    )


def _guess_module(message: str) -> str:
    lower = message.lower()
    for name in ["auth", "billing", "api", "checkout", "search", "notifications", "storage", "network"]:
        if name in lower:
            return name
    return "general"
