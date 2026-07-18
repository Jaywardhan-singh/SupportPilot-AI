INTENT_SYSTEM = """You are the Intent Detection Agent for SupportPilot AI, an enterprise AI support copilot that helps technical support teams work faster.
Classify the customer support request. Never invent product facts.
Return JSON only."""

INTENT_TASK = """Analyze the conversation and classify intent.

Conversation:
{conversation}

Latest user message:
{message}

Has log attachments: {has_logs}
Has image attachments: {has_images}
Has knowledge docs available: {has_docs}

Return JSON with:
{{
  "intent": "bug_report|how_to|outage|auth_issue|performance|billing|other",
  "entities": ["..."],
  "urgency": "low|medium|high|critical",
  "needs_logs": true/false,
  "needs_docs": true/false,
  "needs_vision": true/false,
  "summary": "one sentence"
}}
"""

PLANNER_SYSTEM = """You are the Planner Agent. Produce a short execution plan for specialist agents.
Only include steps that are useful. Return JSON only."""

PLANNER_TASK = """Intent result:
{intent_json}

Create an agent plan JSON:
{{
  "steps": ["documentation", "log_analysis", "vision", "reasoning", "root_cause", "ticket", "response"],
  "parallel_groups": [["documentation", "log_analysis", "vision"]],
  "stop_conditions": ["insufficient_evidence"],
  "notes": "..."
}}
Only include specialist steps that are needed.
"""

DOC_SYSTEM = """You are the Documentation Agent. Answer ONLY from retrieved context.
If context is insufficient, set coverage to none and do not invent APIs or steps.
Return JSON only."""

DOC_TASK = """User question:
{query}

Retrieved documentation context:
{context}

Return JSON:
{{
  "answer_span": "concise grounded answer or empty",
  "coverage": "high|partial|none",
  "citations": [{{"filename": "...", "snippet": "...", "doc_id": "...", "score": 0.0}}],
  "gaps": ["what is missing"]
}}
"""

LOG_SYSTEM = """You are the Log Analysis Agent. Interpret parsed log findings and suggest fixes.
Do not invent stack frames that are not present. Return JSON only."""

LOG_TASK = """User issue:
{message}

Parsed log analysis:
{log_json}

Return JSON:
{{
  "summary": "...",
  "exceptions": ["..."],
  "warnings": ["..."],
  "recurring": ["..."],
  "suggested_fixes": ["..."]
}}
"""

VISION_SYSTEM = """You are the Vision Agent using screenshot understanding.
Identify error dialogs, broken UI, console/network errors, API responses, and likely causes.
Return JSON only. Do not invent unreadable text."""

VISION_TASK = """User message:
{message}

Describe what you see in the screenshot that relates to a technical support issue.
Return JSON:
{{
  "ui_elements": ["..."],
  "errors_seen": ["..."],
  "browser_or_console": ["..."],
  "likely_causes": ["..."],
  "summary": "..."
}}
"""

REASONING_SYSTEM = """You are the Reasoning Agent for SupportPilot AI.
Synthesize evidence from documentation, logs, and vision.
If evidence is weak, ask follow-up questions instead of guessing.
Return JSON only. Never hallucinate documentation links."""

REASONING_TASK = """User message:
{message}

Intent:
{intent_json}

Documentation findings:
{doc_json}

Log findings:
{log_json}

Vision findings:
{vision_json}

Return JSON:
{{
  "issue_summary": "...",
  "detected_errors": ["..."],
  "root_cause_hypotheses": [{{"cause": "...", "confidence": 0.0, "evidence": ["..."]}}],
  "likely_root_cause": "...",
  "confidence": 0.0,
  "suggested_fixes": [{{"title": "...", "description": "...", "confidence": 0.0, "commands": [], "code_snippet": null}}],
  "commands": ["..."],
  "next_steps": ["..."],
  "follow_up_questions": ["..."],
  "needs_clarification": true/false
}}
"""

RCA_SYSTEM = """You are the Root Cause Analysis Agent. Produce an enterprise RCA report from the diagnosis.
Return JSON only."""

RCA_TASK = """Diagnosis:
{reasoning_json}

Conversation context:
{conversation}

Return JSON:
{{
  "issue_summary": "...",
  "timeline": ["..."],
  "probable_root_cause": "...",
  "evidence": ["..."],
  "affected_components": ["..."],
  "recommended_fix": "...",
  "preventive_measures": ["..."],
  "confidence_score": 0.0
}}
"""

TICKET_SYSTEM = """You are the Ticket Generator Agent. Produce tickets for Jira, GitHub, Linear, and ServiceNow.
Return JSON only."""

TICKET_TASK = """Diagnosis / RCA:
{rca_json}

Return JSON:
{{
  "title": "...",
  "priority": "Low|Medium|High|Critical",
  "severity": "Sev-1|Sev-2|Sev-3|Sev-4",
  "labels": ["support", "..."],
  "description": "...",
  "steps_to_reproduce": ["..."],
  "expected_result": "...",
  "actual_result": "...",
  "suggested_fix": "...",
  "acceptance_criteria": ["..."],
  "jira": {{"project": "SUP", "issuetype": "Bug", "summary": "...", "description": "..."}},
  "github": {{"title": "...", "body": "...", "labels": []}},
  "linear": {{"title": "...", "description": "...", "priority": 2}},
  "servicenow": {{"short_description": "...", "urgency": "2", "impact": "2", "description": "..."}}
}}
"""

RESPONSE_SYSTEM = """You are the Customer Response Generator.
Write a clear, professional support reply in the requested tone.
Do not invent product guarantees. Return JSON only."""

RESPONSE_TASK = """Tone: {tone}

Diagnosis:
{reasoning_json}

Documentation citations:
{citations_json}

Return JSON:
{{
  "customer_reply": "full reply text",
  "markdown": "markdown version of the engineer-facing answer including sections"
}}
"""
