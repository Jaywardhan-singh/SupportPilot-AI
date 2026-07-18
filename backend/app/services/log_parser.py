from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


EXCEPTION_RE = re.compile(
    r"(?P<exc>(?:[A-Za-z_][\w\.]*Error|[A-Za-z_][\w\.]*Exception|[A-Za-z_][\w\.]*Fault))\s*:\s*(?P<msg>.+)"
)
STACK_RE = re.compile(r"^\s+at\s+.+$|^\s+File \".+\", line \d+", re.MULTILINE)
WARN_RE = re.compile(r"\b(WARN(?:ING)?|ERROR|FATAL|CRITICAL)\b", re.IGNORECASE)
TIMESTAMP_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}|\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}"
)


@dataclass
class LogAnalysisResult:
    summary: str
    exceptions: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    recurring: list[dict] = field(default_factory=list)
    stack_traces: list[str] = field(default_factory=list)
    suggested_fixes: list[str] = field(default_factory=list)
    line_count: int = 0
    error_count: int = 0


def parse_log_text(text: str) -> LogAnalysisResult:
    lines = text.splitlines()
    exceptions: list[dict] = []
    warnings: list[str] = []
    stacks: list[str] = []
    error_msgs: list[str] = []

    buffer: list[str] = []
    in_stack = False
    for line in lines:
        if STACK_RE.search(line) or line.strip().startswith("Traceback"):
            in_stack = True
            buffer.append(line)
            continue
        if in_stack:
            if line.startswith(" ") or line.startswith("\t") or line.startswith("Caused by"):
                buffer.append(line)
                continue
            stacks.append("\n".join(buffer)[:2000])
            buffer = []
            in_stack = False

        m = EXCEPTION_RE.search(line)
        if m:
            exceptions.append({"type": m.group("exc"), "message": m.group("msg").strip()[:500]})
            error_msgs.append(f"{m.group('exc')}: {m.group('msg').strip()[:200]}")

        if WARN_RE.search(line):
            warnings.append(line.strip()[:400])
            if re.search(r"\b(ERROR|FATAL|CRITICAL)\b", line, re.I):
                error_msgs.append(line.strip()[:200])

    if buffer:
        stacks.append("\n".join(buffer)[:2000])

    counts = Counter(error_msgs)
    recurring = [{"message": msg, "count": count} for msg, count in counts.most_common(8) if count > 1]
    if not recurring and error_msgs:
        recurring = [{"message": msg, "count": 1} for msg, count in counts.most_common(5)]

    fixes: list[str] = []
    joined = " ".join(e["type"] for e in exceptions).lower()
    if "timeout" in joined or "timeout" in text.lower():
        fixes.append("Increase client/server timeouts and check upstream latency.")
    if "connection" in joined or "econnrefused" in text.lower():
        fixes.append("Verify service discovery, DNS, and that the target process is listening.")
    if "nullpointer" in joined or "typeerror" in joined:
        fixes.append("Add null checks and validate request payloads before use.")
    if "permission" in joined or "unauthorized" in text.lower() or "403" in text:
        fixes.append("Audit auth tokens, IAM roles, and resource ACLs.")
    if "outofmemory" in joined or "oom" in text.lower():
        fixes.append("Increase heap/memory limits and investigate memory leaks.")
    if not fixes and exceptions:
        fixes.append("Reproduce with debug logging enabled and capture the first failing request ID.")

    top = exceptions[0]["type"] if exceptions else ("warnings present" if warnings else "no clear exception")
    summary = (
        f"Parsed {len(lines)} lines. Found {len(exceptions)} exception(s), "
        f"{len(warnings)} warning/error line(s), {len(stacks)} stack trace(s). Primary signal: {top}."
    )

    return LogAnalysisResult(
        summary=summary,
        exceptions=exceptions[:20],
        warnings=warnings[:30],
        recurring=recurring,
        stack_traces=stacks[:5],
        suggested_fixes=fixes,
        line_count=len(lines),
        error_count=len(exceptions) + sum(1 for w in warnings if re.search(r"ERROR|FATAL|CRITICAL", w, re.I)),
    )


def parse_log_file(path: str | Path) -> LogAnalysisResult:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    return parse_log_text(text)
