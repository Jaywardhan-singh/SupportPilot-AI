from __future__ import annotations

import json
from typing import Any

from app.agents.state import FixItem, ReasoningResult
from app.prompts.agents import REASONING_SYSTEM, REASONING_TASK
from app.services.llm import generate_structured, llm_available


def run_reasoning(state: dict[str, Any]) -> ReasoningResult:
    doc = state.get("documentation") or {}
    log = state.get("log_analysis") or {}
    vision = state.get("vision") or {}
    intent = state.get("intent") or {}

    evidence_strength = 0.0
    if doc.get("coverage") == "high":
        evidence_strength += 0.35
    elif doc.get("coverage") == "partial":
        evidence_strength += 0.2
    if log.get("exceptions"):
        evidence_strength += 0.35
    elif log.get("summary") and "No log" not in log.get("summary", ""):
        evidence_strength += 0.15
    if vision.get("errors_seen") or vision.get("likely_causes"):
        evidence_strength += 0.25

    heuristic = _heuristic(state, doc, log, vision, evidence_strength)

    if not llm_available():
        return heuristic

    prompt = REASONING_TASK.format(
        message=state.get("message", ""),
        intent_json=json.dumps(intent),
        doc_json=json.dumps(doc),
        log_json=json.dumps(log),
        vision_json=json.dumps(vision),
    )
    result = generate_structured(REASONING_SYSTEM, prompt, ReasoningResult, fallback=heuristic)

    # Guardrail: no hallucination when coverage is none and no log/vision evidence
    weak_docs = doc.get("coverage", "none") == "none"
    no_log = not log.get("exceptions") and not log.get("warnings")
    no_vision = not vision.get("errors_seen") and not vision.get("likely_causes")
    if weak_docs and no_log and no_vision:
        result.needs_clarification = True
        result.confidence = min(result.confidence, 0.35)
        if not result.follow_up_questions:
            result.follow_up_questions = [
                "Can you share the exact error message or HTTP status code?",
                "Which environment is affected (prod/staging/dev) and when did it start?",
                "Please upload recent logs (.log/.txt) or a screenshot of the failure.",
            ]
    return result


def _heuristic(
    state: dict[str, Any],
    doc: dict[str, Any],
    log: dict[str, Any],
    vision: dict[str, Any],
    evidence_strength: float,
) -> ReasoningResult:
    errors = list(log.get("exceptions") or []) + list(vision.get("errors_seen") or [])
    cause = ""
    if log.get("exceptions"):
        cause = f"Application error signal: {log['exceptions'][0]}"
    elif vision.get("likely_causes"):
        cause = vision["likely_causes"][0]
    elif doc.get("answer_span"):
        cause = "Issue appears related to documented behavior; verify configuration against KB."
    else:
        cause = "Insufficient evidence to determine root cause."

    fixes = [
        FixItem(title=f, description=f, confidence=0.55)
        for f in (log.get("suggested_fixes") or [])[:3]
    ]
    # Never treat unrelated KB snippets as "fixes" when vision evidence exists
    if not fixes and doc.get("answer_span") and not (vision.get("summary") or "").strip():
        fixes.append(
            FixItem(
                title="Follow documentation guidance",
                description=doc["answer_span"][:500],
                confidence=0.5,
            )
        )
    if not fixes and vision.get("summary"):
        fixes.append(
            FixItem(
                title="Review extracted screenshot details",
                description=(vision.get("summary") or "")[:500],
                confidence=0.75,
            )
        )

    vision_summary = (vision.get("summary") or "").strip()
    issue_summary = state.get("message", "")[:300]
    if vision_summary and (
        len(issue_summary) < 40
        or "information about" in issue_summary.lower()
        or issue_summary.strip().endswith("?")
    ):
        issue_summary = vision_summary.split("\n")[0][:300]

    needs = evidence_strength < 0.35 and not vision_summary
    follow_ups = []
    if needs:
        follow_ups = [
            "What is the exact error text and timestamp?",
            "Can you upload logs or a screenshot?",
            "Which service/module and environment are impacted?",
        ]
    elif vision.get("errors_seen"):
        follow_ups = [
            "Do you want a summary of PNR / passenger / room status only?",
            "Should I draft a customer reply about the ticket/room status?",
        ]

    next_steps = ["Validate fix in staging", "Monitor error rate for 30 minutes"]
    if vision_summary:
        next_steps = [
            "Confirm PNR and passenger details with the customer",
            "Recheck room booking status if marked NOT BOOKED",
        ]

    return ReasoningResult(
        issue_summary=issue_summary,
        detected_errors=errors[:10],
        likely_root_cause=cause,
        confidence=round(min(0.92, evidence_strength + 0.2), 2),
        suggested_fixes=fixes,
        commands=list({c for fix in fixes for c in fix.commands}),
        next_steps=next_steps,
        follow_up_questions=follow_ups,
        needs_clarification=needs,
        root_cause_hypotheses=[{"cause": cause, "confidence": evidence_strength, "evidence": errors[:3]}],
    )
