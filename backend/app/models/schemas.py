from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


Tone = Literal["professional", "friendly", "technical", "executive", "short", "detailed"]


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ChatRequest(BaseModel):
    conversation_id: str | None = None
    message: str = Field(min_length=1)
    attachment_ids: list[str] = Field(default_factory=list)
    tone: Tone = "professional"
    generate_ticket: bool = True
    generate_rca: bool = True

    @field_validator("attachment_ids", mode="before")
    @classmethod
    def _coerce_attachment_ids(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value] if value else []
        if isinstance(value, list):
            return [str(v) for v in value if v]
        return [str(value)]


class Citation(BaseModel):
    doc_id: str | None = None
    filename: str
    snippet: str
    score: float | None = None
    page: int | None = None


class SuggestedFix(BaseModel):
    title: str
    description: str
    confidence: float = 0.5
    commands: list[str] = Field(default_factory=list)
    code_snippet: str | None = None


class RCAReport(BaseModel):
    issue_summary: str
    timeline: list[str] = Field(default_factory=list)
    probable_root_cause: str
    evidence: list[str] = Field(default_factory=list)
    affected_components: list[str] = Field(default_factory=list)
    recommended_fix: str
    preventive_measures: list[str] = Field(default_factory=list)
    confidence_score: float = 0.0


class TicketPayload(BaseModel):
    title: str
    priority: str = "Medium"
    severity: str = "Sev-3"
    labels: list[str] = Field(default_factory=list)
    description: str
    steps_to_reproduce: list[str] = Field(default_factory=list)
    expected_result: str = ""
    actual_result: str = ""
    suggested_fix: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    jira: dict[str, Any] = Field(default_factory=dict)
    github: dict[str, Any] = Field(default_factory=dict)
    linear: dict[str, Any] = Field(default_factory=dict)
    servicenow: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    issue_summary: str = ""
    detected_errors: list[str] = Field(default_factory=list)
    likely_root_cause: str = ""
    confidence: float = 0.0
    suggested_fixes: list[SuggestedFix] = Field(default_factory=list)
    commands: list[str] = Field(default_factory=list)
    documentation_sources: list[Citation] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    rca: RCAReport | None = None
    ticket: TicketPayload | None = None
    customer_reply: str = ""
    agent_trace: list[dict[str, Any]] = Field(default_factory=list)
    markdown: str = ""


class ConversationOut(BaseModel):
    id: str
    title: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    structured: dict[str, Any] | None = None
    attachment_ids: list[str] = Field(default_factory=list)
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetail(ConversationOut):
    messages: list[MessageOut] = Field(default_factory=list)


class DocumentOut(BaseModel):
    id: str
    filename: str
    original_name: str
    mime_type: str
    size_bytes: int
    category: str
    chunk_count: int
    indexed: bool
    preview_text: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class SearchHit(BaseModel):
    doc_id: str | None
    filename: str
    snippet: str
    score: float


class SearchResponse(BaseModel):
    query: str
    hits: list[SearchHit]


class TicketCreateRequest(BaseModel):
    conversation_id: str | None = None
    title: str | None = None
    description: str | None = None
    priority: str = "Medium"
    severity: str = "Sev-3"
    labels: list[str] = Field(default_factory=list)
    target: Literal["jira", "github", "linear", "servicenow"] = "jira"
    push_github: bool = False
    from_chat: bool = False
    payload: TicketPayload | None = None


class TicketOut(BaseModel):
    id: str
    conversation_id: str | None
    title: str
    priority: str
    severity: str
    status: str
    labels: list[str]
    payload: dict[str, Any]
    target: str
    external_url: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class SettingsOut(BaseModel):
    default_tone: Tone
    model_preference: str
    theme: str
    google_api_configured: bool
    github_configured: bool


class SettingsUpdate(BaseModel):
    default_tone: Tone | None = None
    model_preference: str | None = None
    theme: str | None = None


class AnalyticsOut(BaseModel):
    todays_tickets: int
    resolved_tickets: int
    open_issues: int
    knowledge_docs: int
    recent_chats: int
    resolution_rate: float
    avg_response_ms: float
    issue_frequency: list[dict[str, Any]]
    error_distribution: list[dict[str, Any]]
    top_modules: list[dict[str, Any]]
    common_errors: list[dict[str, Any]]


class UploadResponse(BaseModel):
    id: str
    filename: str
    category: str
    size_bytes: int
    indexed: bool
    preview_text: str
