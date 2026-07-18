from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings


def build_multi_format_ticket(payload: dict[str, Any]) -> dict[str, Any]:
    """Ensure Jira/GitHub/Linear/ServiceNow shaped payloads exist."""
    title = payload.get("title") or "Support issue"
    description = payload.get("description") or ""
    labels = payload.get("labels") or ["support"]
    body = _markdown_body(payload)

    payload.setdefault(
        "jira",
        {
            "project": "SUP",
            "issuetype": "Bug",
            "summary": title,
            "description": description,
            "priority": {"name": payload.get("priority", "Medium")},
            "labels": labels,
        },
    )
    payload.setdefault(
        "github",
        {"title": title, "body": body, "labels": labels},
    )
    payload.setdefault(
        "linear",
        {"title": title, "description": body, "priority": _linear_priority(payload.get("priority"))},
    )
    payload.setdefault(
        "servicenow",
        {
            "short_description": title,
            "description": description,
            "urgency": "2",
            "impact": "2",
            "category": "Software",
        },
    )
    return payload


def _linear_priority(priority: str | None) -> int:
    mapping = {"Critical": 1, "High": 2, "Medium": 3, "Low": 4}
    return mapping.get(priority or "Medium", 3)


def _markdown_body(payload: dict[str, Any]) -> str:
    steps = payload.get("steps_to_reproduce") or []
    criteria = payload.get("acceptance_criteria") or []
    return "\n".join(
        [
            "## Description",
            payload.get("description") or "",
            "",
            "## Steps to reproduce",
            *[f"1. {s}" if False else f"- {s}" for s in steps],
            "",
            f"**Expected:** {payload.get('expected_result') or ''}",
            f"**Actual:** {payload.get('actual_result') or ''}",
            "",
            "## Suggested fix",
            payload.get("suggested_fix") or "",
            "",
            "## Acceptance criteria",
            *[f"- {c}" for c in criteria],
        ]
    )


async def push_github_issue(payload: dict[str, Any]) -> str | None:
    settings = get_settings()
    if not settings.github_token or not settings.github_repo:
        return None
    github = payload.get("github") or {}
    url = f"https://api.github.com/repos/{settings.github_repo}/issues"
    headers = {
        "Authorization": f"Bearer {settings.github_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            url,
            headers=headers,
            json={
                "title": github.get("title") or payload.get("title"),
                "body": github.get("body") or payload.get("description"),
                "labels": github.get("labels") or payload.get("labels") or [],
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("html_url")
