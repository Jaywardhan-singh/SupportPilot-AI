from __future__ import annotations

from typing import Any

from app.agents.state import DocResult
from app.prompts.agents import DOC_SYSTEM, DOC_TASK
from app.rag.retriever import retrieve
from app.services.llm import generate_structured, llm_available


def run_documentation(state: dict[str, Any]) -> DocResult:
    # Screenshot-only turns should not pull unrelated KB resumes into the diagnosis
    if state.get("has_images") and not state.get("has_text_attachments"):
        return DocResult(
            answer_span="",
            coverage="none",
            citations=[],
            gaps=["Skipped knowledge-base retrieval for screenshot-focused turn."],
        )

    query = state.get("message", "")
    hits = retrieve(query, top_k=5)
    if not hits:
        return DocResult(
            answer_span="",
            coverage="none",
            citations=[],
            gaps=["No matching documents in the knowledge base."],
        )

    context = "\n\n".join(
        f"[{h.get('filename')}] (score={h.get('score')})\n{h.get('snippet', '')[:800]}" for h in hits
    )
    citations = [
        {
            "doc_id": h.get("doc_id"),
            "filename": h.get("filename", "unknown"),
            "snippet": (h.get("snippet") or "")[:400],
            "score": h.get("score"),
        }
        for h in hits
    ]

    if not llm_available():
        return DocResult(
            answer_span=hits[0]["snippet"][:500],
            coverage="partial",
            citations=citations,
            gaps=[],
        )

    prompt = DOC_TASK.format(query=query, context=context)
    result = generate_structured(
        DOC_SYSTEM,
        prompt,
        DocResult,
        fallback=DocResult(answer_span="", coverage="partial", citations=citations),
    )
    if not result.citations:
        result.citations = citations
    if result.coverage == "none" and hits:
        result.coverage = "partial"
    return result
