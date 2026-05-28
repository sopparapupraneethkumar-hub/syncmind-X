from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt


ROOT = Path(__file__).resolve().parent


def add_markdown(doc: Document, text: str) -> None:
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line:
            continue
        if line.startswith("# "):
            paragraph = doc.add_heading(line[2:], level=0)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith("## "):
            doc.add_heading(line[3:], level=1)
        elif line.startswith("### "):
            doc.add_heading(line[4:], level=2)
        elif line.startswith("- "):
            doc.add_paragraph(line[2:], style="List Bullet")
        elif line.startswith("1. ") or line[:3] in {f"{i}. " for i in range(2, 10)}:
            doc.add_paragraph(line.split(". ", 1)[1], style="List Number")
        elif line.startswith("```"):
            continue
        else:
            paragraph = doc.add_paragraph()
            add_inline_bold(paragraph, line)


def add_inline_bold(paragraph, line: str) -> None:
    parts = line.split("**")
    for index, part in enumerate(parts):
        run = paragraph.add_run(part)
        run.bold = index % 2 == 1


def format_document(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)

    styles = doc.styles
    styles["Normal"].font.name = "Aptos"
    styles["Normal"].font.size = Pt(11)
    styles["Title"].font.name = "Aptos Display"
    styles["Title"].font.size = Pt(24)
    styles["Heading 1"].font.name = "Aptos Display"
    styles["Heading 1"].font.size = Pt(16)
    styles["Heading 2"].font.name = "Aptos"
    styles["Heading 2"].font.size = Pt(13)


def build(source_name: str, output_name: str) -> None:
    doc = Document()
    format_document(doc)
    add_markdown(doc, (ROOT / source_name).read_text(encoding="utf-8"))
    doc.save(ROOT / output_name)


def build_combined() -> None:
    doc = Document()
    format_document(doc)
    add_markdown(doc, (ROOT / "PPT_READY_REPORT.md").read_text(encoding="utf-8"))
    doc.add_page_break()
    add_markdown(doc, (ROOT / "DETAILED_SPECIAL_REPORT.md").read_text(encoding="utf-8"))
    doc.save(ROOT / "SyncMind_X_All_Reports_Combined.docx")


if __name__ == "__main__":
    build("PPT_READY_REPORT.md", "SyncMind_X_PPT_Ready_Report.docx")
    build("DETAILED_SPECIAL_REPORT.md", "SyncMind_X_Detailed_Special_Report.docx")
    build_combined()
