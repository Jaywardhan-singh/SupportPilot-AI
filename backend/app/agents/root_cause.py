from __future__ import annotations

import json
from typing import Any

from app.agents.state import RCAResult
from app.prompts.agents import RCA_SYSTEM, RCA_TASK
from app.services.llm import generate_structured, llm_available


def run_root_cause(state: dict[str, Any]) -> RCAResult:
    reasoning = state.get("reasoning") or {}
    fallback = RCAResult(
        issue_summary=reasoning.get("issue_summary") or state.get("message", "")[:300],
        timeline=["Issue reported by customer", "Evidence collected by SupportPilot agents", "Diagnosis synthesized"],
        probable_root_cause=reasoning.get("likely_root_cause") or "Undetermined",
        evidence=list(reasoning.get("detected_errors") or [])[:8],
        affected_components=["unknown"],
        recommended_fix=(
            reasoning.get("suggested_fixes", [{}])[0].get("description", "Investigate further")
            if reasoning.get("suggested_fixes")
            else "Collect additional diagnostics"
        ),
        preventive_measures=[
            "Add monitoring/alerts for this failure mode",
            "Document the resolution in the knowledge base",
        ],
        confidence_score=float(reasoning.get("confidence") or 0.4),
    )

    if not llm_available():
        return fallback

    prompt = RCA_TASK.format(
        reasoning_json=json.dumps(reasoning),
        conversation=state.get("conversation", ""),
    )
    return generate_structured(RCA_SYSTEM, prompt, RCAResult, model=None, fallback=fallback)
