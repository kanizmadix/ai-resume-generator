"""
Markdown -> PDF rendering using ReportLab (pure-python, no system deps).

Supports:
  - # / ## / ### headings
  - bullet lists (-, *, •)
  - numbered lists (1., 2., ...)
  - **bold** and *italic* inline
  - horizontal rules (---)
  - paragraphs
"""

from __future__ import annotations

import re
from typing import BinaryIO

from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)


def _build_styles():
    base = getSampleStyleSheet()
    styles = {
        "h1": ParagraphStyle(
            name="H1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=24,
            spaceAfter=4,
            textColor="#1a1d27",
        ),
        "h2": ParagraphStyle(
            name="H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            spaceBefore=12,
            spaceAfter=6,
            textColor="#4338ca",
        ),
        "h3": ParagraphStyle(
            name="H3",
            parent=base["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            spaceBefore=8,
            spaceAfter=2,
            textColor="#111827",
        ),
        "body": ParagraphStyle(
            name="Body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            alignment=TA_LEFT,
            textColor="#1f2937",
            spaceAfter=4,
        ),
        "bullet": ParagraphStyle(
            name="Bullet",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            leftIndent=10,
            textColor="#1f2937",
        ),
    }
    return styles


_INLINE_BOLD = re.compile(r"\*\*(.+?)\*\*")
_INLINE_ITALIC = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")
_INLINE_CODE = re.compile(r"`([^`]+)`")


def _inline(text: str) -> str:
    """Convert basic markdown inline formatting to ReportLab inline tags."""
    # Escape < and >
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = _INLINE_BOLD.sub(r"<b>\1</b>", text)
    text = _INLINE_ITALIC.sub(r"<i>\1</i>", text)
    text = _INLINE_CODE.sub(r'<font face="Courier">\1</font>', text)
    return text


def _is_bullet(line: str) -> bool:
    s = line.lstrip()
    return s.startswith(("- ", "* ", "• "))


def _is_numbered(line: str) -> bool:
    return bool(re.match(r"^\s*\d+\.\s+", line))


def _strip_bullet(line: str) -> str:
    s = line.lstrip()
    for pre in ("- ", "* ", "• "):
        if s.startswith(pre):
            return s[len(pre):]
    return s


def _strip_numbered(line: str) -> str:
    return re.sub(r"^\s*\d+\.\s+", "", line)


def render_resume_pdf(markdown_text: str, output_path: str | BinaryIO) -> str | BinaryIO:
    """
    Render markdown to a clean single-column PDF.
    Returns the output_path on success.
    """
    styles = _build_styles()
    doc = SimpleDocTemplate(
        output_path,
        pagesize=LETTER,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title="Resume",
    )

    flow: list = []
    lines = markdown_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            flow.append(Spacer(1, 4))
            i += 1
            continue

        if stripped == "---":
            flow.append(Spacer(1, 4))
            flow.append(HRFlowable(width="100%", thickness=0.6, color="#d1d5db"))
            flow.append(Spacer(1, 4))
            i += 1
            continue

        if stripped.startswith("# "):
            flow.append(Paragraph(_inline(stripped[2:]), styles["h1"]))
            i += 1
            continue
        if stripped.startswith("## "):
            flow.append(Paragraph(_inline(stripped[3:]), styles["h2"]))
            flow.append(HRFlowable(width="100%", thickness=0.4, color="#e5e7eb"))
            i += 1
            continue
        if stripped.startswith("### "):
            flow.append(Paragraph(_inline(stripped[4:]), styles["h3"]))
            i += 1
            continue

        # Bulleted list block
        if _is_bullet(line):
            items = []
            while i < len(lines) and _is_bullet(lines[i]):
                items.append(
                    ListItem(
                        Paragraph(_inline(_strip_bullet(lines[i])), styles["bullet"]),
                        leftIndent=12,
                    )
                )
                i += 1
            flow.append(
                ListFlowable(
                    items, bulletType="bullet", start="•", leftIndent=14, bulletFontSize=10
                )
            )
            continue

        # Numbered list block
        if _is_numbered(line):
            items = []
            while i < len(lines) and _is_numbered(lines[i]):
                items.append(
                    ListItem(
                        Paragraph(_inline(_strip_numbered(lines[i])), styles["bullet"]),
                        leftIndent=12,
                    )
                )
                i += 1
            flow.append(
                ListFlowable(items, bulletType="1", leftIndent=14, bulletFontSize=10)
            )
            continue

        # Paragraph (collapse adjacent non-empty plain lines)
        para_lines = [stripped]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].lstrip().startswith(("#", "-", "*", "•"))
            and not _is_numbered(lines[i])
            and lines[i].strip() != "---"
        ):
            para_lines.append(lines[i].strip())
            i += 1
        flow.append(Paragraph(_inline(" ".join(para_lines)), styles["body"]))

    doc.build(flow)
    return output_path
