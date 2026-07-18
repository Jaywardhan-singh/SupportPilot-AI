from __future__ import annotations

from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field


class IntentResult(BaseModel):
    intent: str = "other"
    entities: list[str] = Field(default_factory=list)
    urgency: Literal["low", "medium", "high", "critical"] = "medium"
    needs_logs: bool = False
    needs_docs: bool = True
    needs_vision: bool = False
    summary: str = ""


class AgentPlan(BaseModel):
    steps: list[str] = Field(default_factory=lambda: ["reasoning", "response"])
    parallel_groups: list[list[str]] = Field(default_factory=list)
    stop_conditions: list[str] = Field(default_factory=list)
    notes: str = ""


class DocResult(BaseModel):
    answer_span: str = ""
    coverage: Literal["high", "partial", "none"] = "none"
    citations: list[dict[str, Any]] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


class LogAgentResult(BaseModel):
    summary: str = ""
    exceptions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    recurring: list[str] = Field(default_factory=list)
    suggested_fixes: list[str] = Field(default_factory=list)


class VisionResult(BaseModel):
    ui_elements: list[str] = Field(default_factory=list)
    errors_seen: list[str] = Field(default_factory=list)
    browser_or_console: list[str] = Field(default_factory=list)
    likely_causes: list[str] = Field(default_factory=list)
    summary: str = ""


class FixItem(BaseModel):
    title: str = ""
    description: str = ""
    confidence: float = 0.5
    commands: list[str] = Field(default_factory=list)
    code_snippet: str | None = None


class ReasoningResult(BaseModel):
    issue_summary: str = ""
    detected_errors: list[str] = Field(default_factory=list)
    root_cause_hypotheses: list[dict[str, Any]] = Field(default_factory=list)
    likely_root_cause: str = ""
    confidence: float = 0.0
    suggested_fixes: list[FixItem] = Field(default_factory=list)
    commands: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    needs_clarification: bool = False


class RCAResult(BaseModel):
    issue_summary: str = ""
    timeline: list[str] = Field(default_factory=list)
    probable_root_cause: str = ""
    evidence: list[str] = Field(default_factory=list)
    affected_components: list[str] = Field(default_factory=list)
    recommended_fix: str = ""
    preventive_measures: list[str] = Field(default_factory=list)
    confidence_score: float = 0.0


class TicketResult(BaseModel):
    title: str = "Support issue"
    priority: str = "Medium"
    severity: str = "Sev-3"
    labels: list[str] = Field(default_factory=lambda: ["support"])
    description: str = ""
    steps_to_reproduce: list[str] = Field(default_factory=list)
    expected_result: str = ""
    actual_result: str = ""
    suggested_fix: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    jira: dict[str, Any] = Field(default_factory=dict)
    github: dict[str, Any] = Field(default_factory=dict)
    linear: dict[str, Any] = Field(default_factory=dict)
    servicenow: dict[str, Any] = Field(default_factory=dict)


class ResponseResult(BaseModel):
    customer_reply: str = ""
    markdown: str = ""


class ChatState(TypedDict, total=False):
    message: str
    conversation: str
    tone: str
    generate_ticket: bool
    generate_rca: bool
    has_logs: bool
    has_images: bool
    has_docs: bool
    log_text: str
    image_bytes: bytes | None
    image_mime: str
    intent: dict[str, Any]
    plan: dict[str, Any]
    documentation: dict[str, Any]
    log_analysis: dict[str, Any]
    vision: dict[str, Any]
    reasoning: dict[str, Any]
    rca: dict[str, Any]
    ticket: dict[str, Any]
    response: dict[str, Any]
    agent_trace: list[dict[str, Any]]
    final: dict[str, Any]
