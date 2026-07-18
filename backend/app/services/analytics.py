from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.db import AnalyticsEvent, Conversation, Document, Ticket
from app.models.schemas import AnalyticsOut


def record_event(
    db: Session,
    event_type: str,
    *,
    module: str | None = None,
    error_class: str | None = None,
    resolution_ms: int | None = None,
    confidence: float | None = None,
    meta: dict[str, Any] | None = None,
) -> None:
    db.add(
        AnalyticsEvent(
            event_type=event_type,
            module=module,
            error_class=error_class,
            resolution_ms=resolution_ms,
            confidence=confidence,
            meta=meta or {},
        )
    )
    db.commit()


def get_analytics(db: Session) -> AnalyticsOut:
    now = datetime.now(timezone.utc)
    start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = now - timedelta(days=7)

    todays_tickets = (
        db.query(func.count(Ticket.id)).filter(Ticket.created_at >= start_today).scalar() or 0
    )
    resolved_tickets = (
        db.query(func.count(Ticket.id)).filter(Ticket.status == "resolved").scalar() or 0
    )
    open_issues = db.query(func.count(Ticket.id)).filter(Ticket.status == "open").scalar() or 0
    knowledge_docs = (
        db.query(func.count(Document.id)).filter(Document.category == "knowledge").scalar() or 0
    )
    recent_chats = db.query(func.count(Conversation.id)).scalar() or 0

    total_tickets = db.query(func.count(Ticket.id)).scalar() or 0
    resolution_rate = (resolved_tickets / total_tickets) if total_tickets else 0.0

    avg_ms = (
        db.query(func.avg(AnalyticsEvent.resolution_ms))
        .filter(AnalyticsEvent.resolution_ms.isnot(None))
        .scalar()
    )
    avg_response_ms = float(avg_ms or 0)

    events = (
        db.query(AnalyticsEvent)
        .filter(AnalyticsEvent.created_at >= week_ago)
        .order_by(AnalyticsEvent.created_at.asc())
        .all()
    )

    day_counts: Counter[str] = Counter()
    error_counts: Counter[str] = Counter()
    module_counts: Counter[str] = Counter()
    for ev in events:
        day_counts[ev.created_at.strftime("%Y-%m-%d")] += 1
        if ev.error_class:
            error_counts[ev.error_class] += 1
        if ev.module:
            module_counts[ev.module] += 1

    # Fill empty demo-friendly series
    issue_frequency = [{"date": d, "count": c} for d, c in sorted(day_counts.items())]
    if not issue_frequency:
        for i in range(7):
            d = (now - timedelta(days=6 - i)).strftime("%Y-%m-%d")
            issue_frequency.append({"date": d, "count": 0})

    error_distribution = [{"name": k, "value": v} for k, v in error_counts.most_common(8)]
    top_modules = [{"name": k, "value": v} for k, v in module_counts.most_common(8)]
    common_errors = error_distribution[:5]

    return AnalyticsOut(
        todays_tickets=todays_tickets,
        resolved_tickets=resolved_tickets,
        open_issues=open_issues,
        knowledge_docs=knowledge_docs,
        recent_chats=recent_chats,
        resolution_rate=round(resolution_rate, 3),
        avg_response_ms=round(avg_response_ms, 1),
        issue_frequency=issue_frequency,
        error_distribution=error_distribution or [{"name": "No data yet", "value": 1}],
        top_modules=top_modules or [{"name": "No data yet", "value": 1}],
        common_errors=common_errors or [{"name": "No data yet", "value": 0}],
    )
