from __future__ import annotations

from typing import Any

from app.agents.state import AgentPlan, IntentResult
from app.prompts.agents import INTENT_SYSTEM, INTENT_TASK, PLANNER_SYSTEM, PLANNER_TASK
from app.services.llm import generate_structured, llm_available


def run_intent(state: dict[str, Any]) -> IntentResult:
    has_images = bool(state.get("has_images"))
    has_text = bool(state.get("has_text_attachments") or state.get("has_logs"))
    if not llm_available():
        return IntentResult(
            intent="bug_report" if state.get("has_logs") or "error" in state.get("message", "").lower() else "how_to",
            urgency="high" if state.get("has_logs") else "medium",
            needs_logs=bool(state.get("has_logs")),
            needs_docs=bool(state.get("has_docs")) and not (has_images and not has_text),
            needs_vision=has_images,
            summary=state.get("message", "")[:200],
            entities=[],
        )
    prompt = INTENT_TASK.format(
        conversation=state.get("conversation", ""),
        message=state.get("message", ""),
        has_logs=state.get("has_logs", False),
        has_images=state.get("has_images", False),
        has_docs=state.get("has_docs", False),
    )
    fallback = IntentResult(
        intent="bug_report" if state.get("has_logs") or "error" in state.get("message", "").lower() else "how_to",
        urgency="high" if state.get("has_logs") else "medium",
        needs_logs=bool(state.get("has_logs")),
        needs_docs=bool(state.get("has_docs")) and not (has_images and not has_text),
        needs_vision=has_images,
        summary=state.get("message", "")[:200],
        entities=[],
    )
    result = generate_structured(INTENT_SYSTEM, prompt, IntentResult, fallback=fallback)
    if has_images and not has_text:
        result.needs_vision = True
        result.needs_docs = False
    return result


def run_planner(state: dict[str, Any], intent: IntentResult) -> AgentPlan:
    steps = ["reasoning", "response"]
    has_images = bool(state.get("has_images"))
    has_text = bool(state.get("has_text_attachments") or state.get("has_logs"))
    # Screenshot-only: skip documentation agent entirely
    if (intent.needs_docs or state.get("has_docs")) and not (has_images and not has_text):
        steps.insert(0, "documentation")
    if intent.needs_logs or state.get("has_logs"):
        steps.insert(0, "log_analysis")
    if intent.needs_vision or has_images:
        steps.insert(0, "vision")
    if state.get("generate_rca", True):
        steps.append("root_cause")
    if state.get("generate_ticket", True):
        steps.append("ticket")

    # de-dupe preserve order
    seen: set[str] = set()
    ordered = []
    for s in steps:
        if s not in seen:
            seen.add(s)
            ordered.append(s)

    if not llm_available():
        return AgentPlan(
            steps=ordered,
            parallel_groups=[["documentation", "log_analysis", "vision"]],
            notes="heuristic plan (no LLM key)",
        )

    prompt = PLANNER_TASK.format(intent_json=intent.model_dump_json())
    plan = generate_structured(
        PLANNER_SYSTEM,
        prompt,
        AgentPlan,
        fallback=AgentPlan(steps=ordered, parallel_groups=[["documentation", "log_analysis", "vision"]]),
    )
    if not plan.steps:
        plan.steps = ordered
    # Hard guard: never document-search unrelated KB on pure screenshot turns
    if has_images and not has_text:
        plan.steps = [s for s in plan.steps if s != "documentation"]
        if "vision" not in plan.steps:
            plan.steps.insert(0, "vision")
    return plan
