from __future__ import annotations

from typing import Any

from app.agents.state import VisionResult
from app.prompts.agents import VISION_SYSTEM, VISION_TASK
from app.services.image_ocr import extract_text_from_image, summarize_screenshot_text
from app.services.llm import generate_structured, llm_available, llm_unavailable_reason


def run_vision(state: dict[str, Any]) -> VisionResult:
    image_bytes = state.get("image_bytes")
    if not image_bytes:
        return VisionResult(summary="No screenshot provided.")

    # Prefer Gemini Vision when available
    gemini_note = None
    if llm_available():
        prompt = VISION_TASK.format(message=state.get("message", ""))
        result = generate_structured(
            VISION_SYSTEM,
            prompt,
            VisionResult,
            image_bytes=image_bytes,
            mime_type=state.get("image_mime") or "image/png",
            fallback=VisionResult(summary="Could not parse vision response."),
        )
        if result.summary and result.summary != "Could not parse vision response.":
            return result
        gemini_note = "Gemini Vision returned empty (often quota/rate-limit); used offline OCR."
    else:
        gemini_note = llm_unavailable_reason() or "Gemini Vision unavailable"

    # Offline OCR fallback (works without Gemini quota)
    ocr_text = extract_text_from_image(image_bytes)
    parsed = summarize_screenshot_text(ocr_text, state.get("message", ""))
    errors = list(parsed.get("errors_seen") or [])
    if gemini_note:
        errors = [gemini_note] + errors

    return VisionResult(
        summary=parsed["summary"],
        ui_elements=parsed.get("ui_elements") or [],
        errors_seen=errors,
        browser_or_console=[],
        likely_causes=parsed.get("likely_causes") or [],
    )
