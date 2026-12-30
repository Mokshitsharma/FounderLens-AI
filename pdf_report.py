"""One PDF with the numbers, a chart, the findings and the actions."""

from __future__ import annotations

import io
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer

from analysis import Report, number

# DejaVu has the rupee sign, which the built-in PDF fonts do not
FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("Body", str(FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Bold", str(FONTS / "DejaVuSans-Bold.ttf")))
TEXT = ParagraphStyle("text", fontName="Body", fontSize=10, leading=15, spaceAfter=4)
TITLE = ParagraphStyle("title", fontName="Bold", fontSize=20, leading=26, spaceAfter=8)
HEAD = ParagraphStyle("head", fontName="Bold", fontSize=13, leading=18, spaceBefore=12, spaceAfter=6)


def _chart(report: Report) -> Image | None:
    series = report.monthly if report.monthly is not None else report.breakdown
    if series is None:
        return None
    fig, ax = plt.subplots(figsize=(7, 2.8))
    if series is report.monthly:
        ax.plot(series.index, series.values, color="#0f766e", linewidth=2)
    else:
        ax.barh([str(i)[:30] for i in series.head(8).index[::-1]], series.head(8).values[::-1], color="#0f766e")
    ax.set_title(report.main, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    image = io.BytesIO()
    fig.savefig(image, dpi=150, bbox_inches="tight")
    plt.close(fig)
    image.seek(0)
    return Image(image, width=460, height=190, kind="proportional")


def build(name: str, report: Report, trends: list[str], risks: list[str], actions: list[str]) -> bytes:
    story = [
        Paragraph("FounderLens report", TITLE),
        Paragraph(f"{escape(name)} · {date.today():%d %b %Y}", TEXT),
        Paragraph(f"{number(report.rows)} rows, {report.columns} columns, {number(report.missing)} empty cells, {number(report.duplicates)} repeated rows", TEXT),
    ]
    chart = _chart(report)
    if chart:
        story += [Spacer(1, 8), chart]
    for title, lines in (("What is happening", trends), ("Risks", risks), ("What to do next", actions)):
        if lines:
            story.append(Paragraph(title, HEAD))
            story += [Paragraph(f"{i}. {escape(line)}", TEXT) for i, line in enumerate(lines, 1)]
    out = io.BytesIO()
    SimpleDocTemplate(out, pagesize=A4, title="FounderLens report", leftMargin=56, rightMargin=56).build(story)
    return out.getvalue()
