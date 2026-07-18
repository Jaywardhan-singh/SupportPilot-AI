from __future__ import annotations

import json
from typing import Any

from app.agents.state import ResponseResult
from app.prompts.agents import RESPONSE_SYSTEM, RESPONSE_TASK
from app.services.llm import generate_structured, llm_available


def run_response(state: dict[str, Any]) -> ResponseResult:
    tone = state.get("tone") or "professional"
    reasoning = state.get("reasoning") or {}
    citations = (state.get("documentation") or {}).get("citations") or []
    markdown = _build_markdown(reasoning, citations, state)

    tones = {
        "professional": "Thank you for reaching out. We investigated your issue and prepared the findings below.",
        "friendly": "Thanks for flagging this — we've dug in and here's what we found.",
        "technical": "Investigation complete. Technical findings and remediation steps follow.",
        "executive": "Summary for leadership: impact, cause, and remediation path.",
        "short": "Issue reviewed. Key cause and fix below.",
        "detailed": "We completed a full multi-agent investigation. Detailed findings follow.",
    }
    opener = tones.get(tone, tones["professional"])
    cause = reasoning.get("likely_root_cause") or "Additional diagnostics are required."
    fixes = reasoning.get("suggested_fixes") or []
    fix_lines = "\n".join(
        f"- {f.get('title', 'Fix')}: {f.get('description', '')}" for f in fixes[:4]
    ) or "- Collect additional logs and reproduce in a controlled environment."

    follow = reasoning.get("follow_up_questions") or []
    follow_block = ""
    if follow:
        follow_block = "\n\nTo proceed, please share:\n" + "\n".join(f"- {q}" for q in follow)

    reply = (
        f"{opener}\n\n"
        f"**Issue summary:** {reasoning.get('issue_summary') or state.get('message', '')}\n\n"
        f"**Likely root cause:** {cause}\n\n"
        f"**Suggested next actions:**\n{fix_lines}"
        f"{follow_block}\n\n"
        "Please let us know if you need a ticket opened or an RCA PDF exported."
    )

    fallback = ResponseResult(customer_reply=reply, markdown=markdown)
    if not llm_available():
        return fallback

    prompt = RESPONSE_TASK.format(
        tone=tone,
        reasoning_json=json.dumps(reasoning),
        citations_json=json.dumps(citations),
    )
    return generate_structured(RESPONSE_SYSTEM, prompt, ResponseResult, fallback=fallback)


def _build_markdown(reasoning: dict[str, Any], citations: list, state: dict[str, Any]) -> str:
    lines = [
        "## Issue Summary",
        reasoning.get("issue_summary") or state.get("message", ""),
        "",
        "## Detected Errors",
        *[f"- {e}" for e in (reasoning.get("detected_errors") or ["None detected"])],
        "",
        f"## Likely Root Cause\n{reasoning.get('likely_root_cause') or 'Undetermined'}",
        "",
        f"## Confidence\n{int(float(reasoning.get('confidence') or 0) * 100)}%",
        "",
        "## Suggested Fixes",
    ]
    for f in reasoning.get("suggested_fixes") or []:
        lines.append(f"- **{f.get('title', 'Fix')}** ({int(float(f.get('confidence') or 0)*100)}%): {f.get('description', '')}")
        if f.get("commands"):
            lines.append("  ```bash")
            lines.extend(f"  {c}" for c in f["commands"])
            lines.append("  ```")
        if f.get("code_snippet"):
            lines.append("  ```")
            lines.append(f"  {f['code_snippet']}")
            lines.append("  ```")
    lines += ["", "## Documentation Sources"]
    if citations:
        for c in citations[:5]:
            lines.append(f"- {c.get('filename')}: {c.get('snippet', '')[:160]}")
    else:
        lines.append("- No citations available")
    lines += ["", "## Next Steps", *[f"- {s}" for s in (reasoning.get("next_steps") or ["Await customer confirmation"])]]
    if reasoning.get("follow_up_questions"):
        lines += ["", "## Follow-up Questions", *[f"- {q}" for q in reasoning["follow_up_questions"]]]
    return "\n".join(lines)
