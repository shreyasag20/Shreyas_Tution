"""Generate EDUVANCE_Project_Report.docx with 14pt bold headings and 12pt justified 1.5-spaced body."""

from __future__ import annotations

from pathlib import Path
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

DOCS_DIR = Path(__file__).resolve().parent
MD_PATH = DOCS_DIR / "PROJECT_REPORT.md"
OUT_DOCX = DOCS_DIR / "EDUVANCE_Project_Report.docx"
SCREENSHOT_PATH = DOCS_DIR / "screenshots" / "app_preview.png"


def _set_run_font(run, size_pt: int, bold: bool = False) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.bold = bold


def _add_body_paragraph(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    _set_run_font(run, 12, bold=False)


def _add_heading_14_bold(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    _set_run_font(run, 14, bold=True)


def build_docx() -> None:
    doc = Document()

    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line == "---":
            continue

        if line.startswith("!"):
            if SCREENSHOT_PATH.exists():
                img_p = doc.add_paragraph()
                img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                img_p.add_run().add_picture(str(SCREENSHOT_PATH), width=Inches(5.8))
            continue

        if line.startswith(("# ", "## ", "### ")):
            clean_heading = re.sub(r"^#+\s*", "", line)
            _add_heading_14_bold(doc, clean_heading)
            continue

        clean_text = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
        clean_text = clean_text.replace("`", "")
        _add_body_paragraph(doc, clean_text)

    doc.save(str(OUT_DOCX))
    print(f"Saved {OUT_DOCX}")


if __name__ == "__main__":
    build_docx()
