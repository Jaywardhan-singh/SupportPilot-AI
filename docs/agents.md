# Agents

Each agent has a **system prompt**, **task prompt**, **Pydantic output schema**, and **guardrails**.

| Agent | Role | Output highlights |
|---|---|---|
| Supervisor | Orchestrates the graph, skips unused specialists | `agent_trace`, final compose |
| Intent | Classifies intent/urgency/needs | `intent`, `urgency`, `needs_*` |
| Planner | Selects execution steps | `steps`, `parallel_groups` |
| Documentation | RAG retrieve + grounded answer | `coverage`, `citations` |
| Log Analysis | Parse + interpret logs | `exceptions`, `suggested_fixes` |
| Vision | Gemini Vision screenshot understanding | `errors_seen`, `likely_causes` |
| Reasoning | Synthesize evidence | `confidence`, `follow_up_questions` |
| Root Cause | Enterprise RCA | `probable_root_cause`, `preventive_measures` |
| Ticket | Multi-target ticket payloads | `jira`, `github`, `linear`, `servicenow` |
| Response | Tone-aware customer reply + markdown | `customer_reply`, `markdown` |

Prompts live in [`backend/app/prompts/agents.py`](../backend/app/prompts/agents.py).

Schemas live in [`backend/app/agents/state.py`](../backend/app/agents/state.py).

Orchestration lives in [`backend/app/agents/graph.py`](../backend/app/agents/graph.py).
