"""Extract searchable text from archive document formats."""
from __future__ import annotations

from pathlib import Path
import re
import zipfile
import xml.etree.ElementTree as ET


def _clean_text(value: str) -> str:
    lines = []
    for line in value.replace("\x00", "").splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def _extract_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as document:
        xml = document.read("word/document.xml")
    root = ET.fromstring(xml)
    paragraphs = []
    for paragraph in root.iter():
        if paragraph.tag.rsplit("}", 1)[-1] != "p":
            continue
        parts = [
            node.text or ""
            for node in paragraph.iter()
            if node.tag.rsplit("}", 1)[-1] == "t"
        ]
        if parts:
            paragraphs.append("".join(parts))
    return _clean_text("\n".join(paragraphs))


def _extract_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""

    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "") for page in reader.pages]
    return _clean_text("\n".join(pages))


def extract_document_text(path: Path) -> str:
    """Return normalized text; an empty string means no text layer was found."""
    try:
        suffix = path.suffix.lower()
        if suffix in {".md", ".txt"}:
            return _clean_text(path.read_text(encoding="utf-8", errors="replace"))
        if suffix == ".docx":
            return _extract_docx(path)
        if suffix == ".pdf":
            return _extract_pdf(path)
        return ""
    except (OSError, ValueError, zipfile.BadZipFile, ET.ParseError):
        return ""
