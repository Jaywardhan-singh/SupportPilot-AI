from __future__ import annotations

from pathlib import Path

from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from markdown import markdown as md_to_html
from pypdf import PdfReader


def parse_file(path: str | Path) -> str:
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _parse_pdf(path)
    if ext == ".docx":
        return _parse_docx(path)
    if ext in {".html", ".htm"}:
        return _parse_html(path.read_text(encoding="utf-8", errors="ignore"))
    if ext in {".md", ".markdown"}:
        html = md_to_html(path.read_text(encoding="utf-8", errors="ignore"))
        return _parse_html(html)
    return path.read_text(encoding="utf-8", errors="ignore")


def _parse_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    parts: list[str] = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            parts.append(f"[page {i + 1}]\n{text}")
    return "\n\n".join(parts)


def _parse_docx(path: Path) -> str:
    doc = DocxDocument(str(path))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def _parse_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text("\n", strip=True)
