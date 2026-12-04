"""Render Atlas_CareerPilot_Viva_Guide.md to a readable PDF."""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
)


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "Atlas_CareerPilot_Viva_Guide.md"
OUTPUT = ROOT / "Atlas_CareerPilot_Viva_Guide.pdf"


def paragraph_text(text: str) -> str:
    value = escape(text)
    value = value.replace("`", "")
    return value


def build():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Cover", parent=styles["Title"], fontSize=25, leading=30, textColor=colors.HexColor("#173b70"), alignment=TA_CENTER, spaceAfter=12))
    styles.add(ParagraphStyle(name="Subtitle", parent=styles["Normal"], fontSize=12, leading=17, textColor=colors.HexColor("#52647a"), alignment=TA_CENTER, spaceAfter=24))
    styles.add(ParagraphStyle(name="H1Custom", parent=styles["Heading1"], fontSize=18, leading=22, textColor=colors.HexColor("#173b70"), spaceBefore=15, spaceAfter=8))
    styles.add(ParagraphStyle(name="H2Custom", parent=styles["Heading2"], fontSize=13, leading=17, textColor=colors.HexColor("#245c9d"), spaceBefore=11, spaceAfter=5))
    styles.add(ParagraphStyle(name="BodyCustom", parent=styles["BodyText"], fontSize=9.5, leading=14, spaceAfter=6))
    styles.add(ParagraphStyle(name="BulletCustom", parent=styles["BodyText"], fontSize=9.3, leading=13, leftIndent=13, firstLineIndent=-7, spaceAfter=3))
    styles.add(ParagraphStyle(name="CodeCustom", parent=styles["Code"], fontName="Courier", fontSize=7.5, leading=10, leftIndent=10, rightIndent=10, borderColor=colors.HexColor("#d9e3ef"), borderWidth=.5, borderPadding=7, backColor=colors.HexColor("#f3f6fa"), spaceBefore=4, spaceAfter=8))

    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm, title="Atlas CareerPilot Viva Guide", author="Atlas CareerPilot")
    story = []
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    in_code = False
    code = []
    first_title = True
    bullets = []

    def flush_bullets():
        nonlocal bullets
        if bullets:
            story.append(ListFlowable([ListItem(Paragraph(paragraph_text(item), styles["BulletCustom"])) for item in bullets], bulletType="bullet", start="circle", leftIndent=14))
            story.append(Spacer(1, 3))
            bullets = []

    for line in lines:
        if line.startswith("```"):
            flush_bullets()
            if in_code:
                story.append(Preformatted("\n".join(code), styles["CodeCustom"]))
                code = []
            in_code = not in_code
            continue
        if in_code:
            code.append(line)
            continue
        if line.startswith("- "):
            bullets.append(line[2:])
            continue
        flush_bullets()
        if not line.strip():
            story.append(Spacer(1, 3))
        elif line.startswith("# "):
            if first_title:
                story.append(Spacer(1, 35))
                story.append(Paragraph(paragraph_text(line[2:]), styles["Cover"]))
                story.append(Paragraph("End-Term Oral Examination Revision Guide", styles["Subtitle"]))
                first_title = False
            else:
                story.append(Paragraph(paragraph_text(line[2:]), styles["H1Custom"]))
        elif line.startswith("## "):
            if line[3:] != "End-Term Viva Revision Guide":
                story.append(Paragraph(paragraph_text(line[3:]), styles["H1Custom"]))
        elif line.startswith("### "):
            story.append(Paragraph(paragraph_text(line[4:]), styles["H2Custom"]))
        elif line.startswith("> "):
            story.append(Paragraph("<i>" + paragraph_text(line[2:]) + "</i>", styles["BodyCustom"]))
        else:
            story.append(Paragraph(paragraph_text(line), styles["BodyCustom"]))
    flush_bullets()

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d9e3ef"))
        canvas.line(18 * mm, 12 * mm, A4[0] - 18 * mm, 12 * mm)
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#65768a"))
        canvas.drawString(18 * mm, 7 * mm, "Atlas CareerPilot · Viva Revision Guide")
        canvas.drawRightString(A4[0] - 18 * mm, 7 * mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(OUTPUT)


if __name__ == "__main__":
    build()
