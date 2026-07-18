from __future__ import annotations

import json
import logging
import re
import time
from functools import lru_cache
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

T = TypeVar("T", bound=BaseModel)
logger = logging.getLogger(__name__)

# After quota/auth failures, skip Gemini briefly and use heuristics.
_llm_cooldown_until = 0.0


@lru_cache
def get_genai():
    settings = get_settings()
    if not settings.google_api_key:
        return None
    import google.generativeai as genai

    genai.configure(api_key=settings.google_api_key)
    return genai


def llm_available() -> bool:
    if time.time() < _llm_cooldown_until:
        return False
    return bool(get_settings().google_api_key and get_genai())


def llm_unavailable_reason() -> str | None:
    """Human-readable reason when Gemini cannot be used (or None if usable)."""
    if not get_settings().google_api_key:
        return "GOOGLE_API_KEY is not configured"
    if get_genai() is None:
        return "Gemini client failed to initialize"
    if time.time() < _llm_cooldown_until:
        wait = max(1, int(_llm_cooldown_until - time.time()))
        return f"Gemini temporarily unavailable (quota/rate limit). Retry in ~{wait}s or use offline OCR"
    return None


def _trip_cooldown(seconds: float = 60.0) -> None:
    global _llm_cooldown_until
    _llm_cooldown_until = time.time() + seconds


def generate_text(
    system: str,
    prompt: str,
    *,
    model: str | None = None,
    temperature: float = 0.2,
    image_bytes: bytes | None = None,
    mime_type: str = "image/png",
) -> str:
    settings = get_settings()
    genai = get_genai()
    if genai is None or not llm_available():
        return ""

    model_name = model or settings.gemini_model
    try:
        m = genai.GenerativeModel(model_name=model_name, system_instruction=system)
        parts: list[Any] = [prompt]
        if image_bytes:
            parts = [
                {"mime_type": mime_type, "data": image_bytes},
                prompt,
            ]
        response = m.generate_content(
            parts,
            generation_config={
                "temperature": temperature,
                "response_mime_type": "application/json",
            },
        )
        return (response.text or "").strip()
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        logger.warning("Gemini call failed: %s", msg[:300])
        if "429" in msg or "quota" in msg.lower() or "rate" in msg.lower():
            _trip_cooldown(90.0)
        elif "401" in msg or "403" in msg or "api key" in msg.lower():
            _trip_cooldown(300.0)
        else:
            _trip_cooldown(30.0)
        return ""


def parse_json_object(text: str) -> dict[str, Any]:
    if not text:
        return {}
    text = text.strip()
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                data = json.loads(match.group(0))
                return data if isinstance(data, dict) else {}
            except json.JSONDecodeError:
                return {}
    return {}


def generate_structured(
    system: str,
    prompt: str,
    schema: type[T],
    *,
    model: str | None = None,
    temperature: float = 0.2,
    image_bytes: bytes | None = None,
    mime_type: str = "image/png",
    fallback: T | None = None,
) -> T:
    raw = generate_text(
        system,
        prompt + "\n\nRespond with valid JSON only matching the required schema.",
        model=model,
        temperature=temperature,
        image_bytes=image_bytes,
        mime_type=mime_type,
    )
    data = parse_json_object(raw)
    try:
        if not data and fallback is not None:
            return fallback
        return schema.model_validate(data)
    except ValidationError:
        if fallback is not None:
            return fallback
        return schema.model_validate({})
