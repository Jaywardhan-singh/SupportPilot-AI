from __future__ import annotations

from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def export_rca_pdf(rca: dict[str, Any], output_path: str | Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(output_path), pagesize=letter)
    story = [
        Paragraph("SupportPilot AI — Root Cause Analysis", styles["Title"]),
        Spacer(1, 12),
    ]

    def section(title: str, body: str) -> None:
        story.append(Paragraph(title, styles["Heading2"]))
        story.append(Paragraph((body or "—").replace("\n", "<br/>"), styles["BodyText"]))
        story.append(Spacer(1, 8))

    section("Issue Summary", rca.get("issue_summary", ""))
    section("Probable Root Cause", rca.get("probable_root_cause", ""))
    section("Recommended Fix", rca.get("recommended_fix", ""))
    section("Confidence Score", f"{float(rca.get('confidence_score') or 0) * 100:.0f}%")

    timeline = rca.get("timeline") or []
    section("Timeline", "<br/>".join(f"• {t}" for t in timeline) or "—")
    evidence = rca.get("evidence") or []
    section("Evidence", "<br/>".join(f"• {e}" for e in evidence) or "—")
    components = rca.get("affected_components") or []
    section("Affected Components", "<br/>".join(f"• {c}" for c in components) or "—")
    preventive = rca.get("preventive_measures") or []
    section("Preventive Measures", "<br/>".join(f"• {p}" for p in preventive) or "—")

    doc.build(story)
    return output_path
