from __future__ import annotations

import json
from typing import Any

from app.agents.state import LogAgentResult
from app.prompts.agents import LOG_SYSTEM, LOG_TASK
from app.services.llm import generate_structured, llm_available
from app.services.log_parser import parse_log_text


def run_log_analysis(state: dict[str, Any]) -> LogAgentResult:
    log_text = state.get("log_text") or ""
    if not log_text.strip():
        return LogAgentResult(summary="No log content provided.")

    parsed = parse_log_text(log_text)
    base = LogAgentResult(
        summary=parsed.summary,
        exceptions=[f"{e['type']}: {e['message']}" for e in parsed.exceptions],
        warnings=parsed.warnings[:15],
        recurring=[f"{r['message']} (x{r['count']})" for r in parsed.recurring],
        suggested_fixes=parsed.suggested_fixes,
    )

    if not llm_available():
        return base

    prompt = LOG_TASK.format(
        message=state.get("message", ""),
        log_json=json.dumps(base.model_dump(), indent=2),
    )
    return generate_structured(LOG_SYSTEM, prompt, LogAgentResult, fallback=base)
