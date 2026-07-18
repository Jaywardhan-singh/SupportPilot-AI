from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.db import Message, User, UserSettings
from app.models.schemas import AnalyticsOut, SettingsOut, SettingsUpdate
from app.services.analytics import get_analytics
from app.services.pdf_export import export_rca_pdf

router = APIRouter(prefix="/api", tags=["analytics-settings-rca"])


@router.get("/analytics", response_model=AnalyticsOut)
def analytics(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AnalyticsOut:
    _ = user
    return get_analytics(db)


@router.get("/settings", response_model=SettingsOut)
def get_settings_api(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SettingsOut:
    settings = get_settings()
    row = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not row:
        row = UserSettings(user_id=user.id)
        db.add(row)
        db.commit()
        db.refresh(row)
    return SettingsOut(
        default_tone=row.default_tone,  # type: ignore[arg-type]
        model_preference=row.model_preference,
        theme=row.theme,
        google_api_configured=bool(settings.google_api_key),
        github_configured=bool(settings.github_token and settings.github_repo),
    )


@router.patch("/settings", response_model=SettingsOut)
def update_settings(
    payload: SettingsUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SettingsOut:
    row = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not row:
        row = UserSettings(user_id=user.id)
        db.add(row)
    if payload.default_tone is not None:
        row.default_tone = payload.default_tone
    if payload.model_preference is not None:
        row.model_preference = payload.model_preference
    if payload.theme is not None:
        row.theme = payload.theme
    db.commit()
    db.refresh(row)
    settings = get_settings()
    return SettingsOut(
        default_tone=row.default_tone,  # type: ignore[arg-type]
        model_preference=row.model_preference,
        theme=row.theme,
        google_api_configured=bool(settings.google_api_key),
        github_configured=bool(settings.github_token and settings.github_repo),
    )


@router.post("/rca/{conversation_id}/export")
def export_rca(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> FileResponse:
    msg = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id, Message.role == "assistant")
        .order_by(Message.created_at.desc())
        .first()
    )
    if not msg or not msg.structured or not msg.structured.get("rca"):
        raise HTTPException(status_code=404, detail="RCA not found for conversation")
    settings = get_settings()
    out = Path(settings.upload_dir) / f"rca_{conversation_id}.pdf"
    export_rca_pdf(msg.structured["rca"], out)
    return FileResponse(path=str(out), filename=f"rca_{conversation_id}.pdf", media_type="application/pdf")
