from __future__ import annotations

from typing import Any, Callable

from app.agents.documentation import run_documentation
from app.agents.intent import run_intent, run_planner
from app.agents.log_analysis import run_log_analysis
from app.agents.reasoning import run_reasoning
from app.agents.response import run_response
from app.agents.root_cause import run_root_cause
from app.agents.ticket import run_ticket
from app.agents.vision import run_vision


def _trace(agent: str, detail: str) -> dict[str, Any]:
    return {"agent": agent, "detail": detail}


def run_support_graph(state: dict[str, Any], on_event: Callable[[str, dict], None] | None = None) -> dict[str, Any]:
    """Orchestrated multi-agent pipeline (LangGraph-style supervisor).

    Uses an explicit supervisor loop so the system never collapses to a single LLM call.
    LangGraph StateGraph is mirrored in control flow for reliability in hackathon demos.
    """

    def emit(event: str, payload: dict[str, Any]) -> None:
        if on_event:
            on_event(event, payload)

    trace: list[dict[str, Any]] = list(state.get("agent_trace") or [])

    emit("agent", {"name": "supervisor", "status": "started"})
    emit("agent", {"name": "intent", "status": "running"})
    intent = run_intent(state)
    state["intent"] = intent.model_dump()
    trace.append(_trace("intent", intent.summary or intent.intent))
    emit("agent", {"name": "intent", "status": "done", "result": state["intent"]})

    emit("agent", {"name": "planner", "status": "running"})
    plan = run_planner(state, intent)
    state["plan"] = plan.model_dump()
    trace.append(_trace("planner", ", ".join(plan.steps)))
    emit("agent", {"name": "planner", "status": "done", "result": state["plan"]})

    steps = set(plan.steps)

    if ("documentation" in steps or intent.needs_docs) and not (
        state.get("has_images") and not state.get("has_text_attachments")
    ):
        emit("agent", {"name": "documentation", "status": "running"})
        doc = run_documentation(state)
        state["documentation"] = doc.model_dump()
        trace.append(_trace("documentation", f"coverage={doc.coverage}"))
        emit("agent", {"name": "documentation", "status": "done"})
    else:
        state["documentation"] = {"coverage": "none", "citations": [], "answer_span": "", "gaps": []}

    if "log_analysis" in steps or state.get("has_logs"):
        emit("agent", {"name": "log_analysis", "status": "running"})
        log_result = run_log_analysis(state)
        state["log_analysis"] = log_result.model_dump()
        trace.append(_trace("log_analysis", log_result.summary[:160]))
        emit("agent", {"name": "log_analysis", "status": "done"})
    else:
        state["log_analysis"] = {"summary": "skipped", "exceptions": [], "warnings": [], "suggested_fixes": []}

    if "vision" in steps or state.get("has_images"):
        emit("agent", {"name": "vision", "status": "running"})
        vision = run_vision(state)
        state["vision"] = vision.model_dump()
        trace.append(_trace("vision", vision.summary[:160]))
        emit("agent", {"name": "vision", "status": "done"})
    else:
        state["vision"] = {"summary": "skipped", "errors_seen": [], "likely_causes": []}

    emit("agent", {"name": "reasoning", "status": "running"})
    reasoning = run_reasoning(state)
    state["reasoning"] = reasoning.model_dump()
    trace.append(_trace("reasoning", f"confidence={reasoning.confidence}"))
    emit("agent", {"name": "reasoning", "status": "done"})

    if reasoning.needs_clarification and reasoning.confidence < 0.4:
        # Short-circuit ticket/RCA when evidence is too weak
        state["generate_rca"] = False
        state["generate_ticket"] = False

    if state.get("generate_rca", True) and "root_cause" in steps:
        emit("agent", {"name": "root_cause", "status": "running"})
        rca = run_root_cause(state)
        state["rca"] = rca.model_dump()
        trace.append(_trace("root_cause", rca.probable_root_cause[:160]))
        emit("agent", {"name": "root_cause", "status": "done"})
    else:
        state["rca"] = None

    if state.get("generate_ticket", True) and "ticket" in steps:
        emit("agent", {"name": "ticket", "status": "running"})
        ticket = run_ticket(state)
        state["ticket"] = ticket.model_dump()
        trace.append(_trace("ticket", ticket.title))
        emit("agent", {"name": "ticket", "status": "done"})
    else:
        state["ticket"] = None

    emit("agent", {"name": "response", "status": "running"})
    response = run_response(state)
    state["response"] = response.model_dump()
    trace.append(_trace("response", "customer reply generated"))
    emit("agent", {"name": "response", "status": "done"})

    state["agent_trace"] = trace
    state["final"] = _compose_final(state)
    emit("final", state["final"])
    emit("agent", {"name": "supervisor", "status": "completed"})
    return state


def _compose_final(state: dict[str, Any]) -> dict[str, Any]:
    reasoning = state.get("reasoning") or {}
    doc = state.get("documentation") or {}
    response = state.get("response") or {}
    return {
        "issue_summary": reasoning.get("issue_summary") or "",
        "detected_errors": reasoning.get("detected_errors") or [],
        "likely_root_cause": reasoning.get("likely_root_cause") or "",
        "confidence": reasoning.get("confidence") or 0.0,
        "suggested_fixes": reasoning.get("suggested_fixes") or [],
        "commands": reasoning.get("commands") or [],
        "documentation_sources": doc.get("citations") or [],
        "next_steps": reasoning.get("next_steps") or [],
        "follow_up_questions": reasoning.get("follow_up_questions") or [],
        "rca": state.get("rca"),
        "ticket": state.get("ticket"),
        "customer_reply": response.get("customer_reply") or "",
        "markdown": response.get("markdown") or "",
        "agent_trace": state.get("agent_trace") or [],
    }


def build_langgraph():
    """Compile the LangGraph StateGraph used for architecture demos / optional invoke path."""
    try:
        from langgraph.graph import END, StateGraph
    except ImportError:
        return None

    from app.agents.state import IntentResult

    graph: StateGraph = StateGraph(dict)

    def intent_node(s: dict[str, Any]) -> dict[str, Any]:
        intent = run_intent(s)
        s["intent"] = intent.model_dump()
        return s

    def plan_node(s: dict[str, Any]) -> dict[str, Any]:
        intent = IntentResult.model_validate(s.get("intent") or {})
        plan = run_planner(s, intent)
        s["plan"] = plan.model_dump()
        return s

    def specialists_node(s: dict[str, Any]) -> dict[str, Any]:
        plan_steps = set((s.get("plan") or {}).get("steps") or [])
        if "documentation" in plan_steps or (s.get("has_docs") and not (s.get("has_images") and not s.get("has_text_attachments"))):
            s["documentation"] = run_documentation(s).model_dump()
        else:
            s["documentation"] = {"coverage": "none", "citations": [], "answer_span": "", "gaps": []}
        if "log_analysis" in plan_steps or s.get("has_logs"):
            s["log_analysis"] = run_log_analysis(s).model_dump()
        else:
            s["log_analysis"] = {"summary": "skipped", "exceptions": [], "warnings": [], "suggested_fixes": []}
        if "vision" in plan_steps or s.get("has_images"):
            s["vision"] = run_vision(s).model_dump()
        else:
            s["vision"] = {"summary": "skipped", "errors_seen": [], "likely_causes": []}
        return s

    def reason_node(s: dict[str, Any]) -> dict[str, Any]:
        reasoning = run_reasoning(s)
        s["reasoning"] = reasoning.model_dump()
        if reasoning.needs_clarification and reasoning.confidence < 0.4:
            s["generate_rca"] = False
            s["generate_ticket"] = False
        return s

    def outputs_node(s: dict[str, Any]) -> dict[str, Any]:
        plan_steps = set((s.get("plan") or {}).get("steps") or [])
        if s.get("generate_rca", True) and "root_cause" in plan_steps:
            s["rca"] = run_root_cause(s).model_dump()
        else:
            s["rca"] = None
        if s.get("generate_ticket", True) and "ticket" in plan_steps:
            s["ticket"] = run_ticket(s).model_dump()
        else:
            s["ticket"] = None
        s["response"] = run_response(s).model_dump()
        s["final"] = _compose_final(s)
        return s

    graph.add_node("intent", intent_node)
    graph.add_node("planner", plan_node)
    graph.add_node("specialists", specialists_node)
    graph.add_node("reasoning", reason_node)
    graph.add_node("outputs", outputs_node)
    graph.set_entry_point("intent")
    graph.add_edge("intent", "planner")
    graph.add_edge("planner", "specialists")
    graph.add_edge("specialists", "reasoning")
    graph.add_edge("reasoning", "outputs")
    graph.add_edge("outputs", END)
    return graph.compile()
