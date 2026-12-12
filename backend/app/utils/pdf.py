from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

FOOTER = "CareBridge AI - educational and organizational tool. Not medical advice."


def latin_only(text: str) -> bool:
    try:
        text.encode("latin-1")
        return True
    except UnicodeEncodeError:
        return False


def summary_pdf(title: str, content: str, is_demo: bool, generated: str) -> bytes:
    styles = getSampleStyleSheet()
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor="#0f766e", spaceBefore=10, spaceAfter=4)
    body = styles["BodyText"]
    story = [Paragraph(escape(title), styles["Title"]),
             Paragraph(escape(f"Generated {generated}" + ("  |  DEMO response (rule-based, no AI key)" if is_demo else "")), styles["Italic"]),
             Spacer(1, 6 * mm)]
    bullets: list = []

    def flush():
        nonlocal bullets
        if bullets:
            story.append(ListFlowable([ListItem(Paragraph(escape(b), body)) for b in bullets], bulletType="bullet", leftIndent=14))
            bullets = []

    for line in content.splitlines():
        if line.startswith("## "):
            flush()
            story.append(Paragraph(escape(line[3:]), h2))
        elif line.startswith("- "):
            bullets.append(line[2:])
        elif line.strip():
            flush()
            story.append(Paragraph(escape(line), body))
    flush()

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(20 * mm, 10 * mm, FOOTER)
        canvas.drawRightString(190 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title=title).build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
