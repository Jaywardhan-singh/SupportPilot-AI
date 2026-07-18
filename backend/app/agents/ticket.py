from __future__ import annotations

import json
from typing import Any

from app.agents.state import TicketResult
from app.prompts.agents import TICKET_SYSTEM, TICKET_TASK
from app.services.llm import generate_structured, llm_available


def run_ticket(state: dict[str, Any]) -> TicketResult:
    rca = state.get("rca") or state.get("reasoning") or {}
    title = (rca.get("issue_summary") or state.get("message") or "Support issue")[:120]
    description = rca.get("probable_root_cause") or rca.get("likely_root_cause") or state.get("message", "")
    fix = rca.get("recommended_fix") or ""
    if not fix and state.get("reasoning", {}).get("suggested_fixes"):
        fix = state["reasoning"]["suggested_fixes"][0].get("description", "")

    fallback = TicketResult(
        title=title,
        priority="High" if (state.get("intent") or {}).get("urgency") in {"high", "critical"} else "Medium",
        severity="Sev-2" if (state.get("intent") or {}).get("urgency") == "critical" else "Sev-3",
        labels=["support", "supportpilot"],
        description=description,
        steps_to_reproduce=["Reproduce using customer steps", "Capture logs and request IDs"],
        expected_result="Feature works without errors",
        actual_result=state.get("message", "")[:500],
        suggested_fix=fix,
        acceptance_criteria=["Issue no longer reproduces", "Monitoring shows recovery"],
        jira={"project": "SUP", "issuetype": "Bug", "summary": title, "description": description},
        github={"title": title, "body": f"## Description\n{description}\n\n## Suggested fix\n{fix}", "labels": ["bug", "support"]},
        linear={"title": title, "description": description, "priority": 2},
        servicenow={
            "short_description": title,
            "urgency": "2",
            "impact": "2",
            "description": description,
        },
    )

    if not llm_available():
        return fallback

    prompt = TICKET_TASK.format(rca_json=json.dumps(rca))
    return generate_structured(TICKET_SYSTEM, prompt, TicketResult, fallback=fallback)
