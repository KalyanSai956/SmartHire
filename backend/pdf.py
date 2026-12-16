import io
import os
import re
from html import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate

from backend.services.resume_rewriter.report import display_kind

for font, suffix in [("Body", ""), ("Strong", "-Bold")]:
    path = (
        "C:/Windows/Fonts/arial" + ("bd" if suffix else "") + ".ttf"
        if os.name == "nt"
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans" + suffix + ".ttf"
    )
    pdfmetrics.registerFont(TTFont(font, path))

LINK = re.compile(
    r"(?:https?://|www\.|(?:linkedin|github)\.com/)[^\s<>]+|[\w.+-]+@[\w.-]+\.\w+",
    re.IGNORECASE,
)


def linked(text):
    out = ""
    last = 0
    for m in LINK.finditer(text):
        raw = m[0].rstrip(".,);")
        href = (
            raw
            if raw.lower().startswith(("http://", "https://"))
            else ("mailto:" if "@" in raw else "https://") + raw
        )
        out += (
            escape(text[last : m.start()])
            + f'<link color="#165f70" href="{escape(href)}">{escape(raw)}</link>'
        )
        last = m.start() + len(raw)
    return out + escape(text[last:])


def labeled_text(block):
    text = block["current"]
    parts = []
    for label, url in block.get("links", []):
        before, found, after = text.partition(label)
        if not found:
            parts.append(linked(url) + " ")
            continue
        parts.extend(
            [
                linked(before),
                f'<link color="#165f70" href="{escape(url)}">{escape(label)}</link>',
            ]
        )
        text = after
    return "".join(parts) + linked(text)


def render(data):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=42, rightMargin=42, topMargin=38, bottomMargin=38
    )
    story = []
    for b in data["blocks"]:
        if not b["current"]:
            continue
        kind = display_kind(b)
        heading = kind == "heading"
        size = 19 if kind == "header_name" else 11 if heading else 10
        style = ParagraphStyle(
            kind,
            fontName="Strong"
            if kind in ("heading", "header_name", "entry")
            else "Body",
            fontSize=size,
            leading=size * 1.32,
            spaceBefore=7 if heading else 0,
            spaceAfter=4,
            keepWithNext=heading,
            leftIndent=14 if kind == "bullet" else 0,
            bulletFontName="Body",
        )
        story.append(
            Paragraph(
                labeled_text(b),
                style,
                bulletText="•" if kind == "bullet" else None,
            )
        )
    doc.build(story)
    return buf.getvalue(), doc.page


def render_report(data):
    """Stand-alone diagnostic report. Never append feedback to the application PDF."""
    from reportlab.lib import colors
    from reportlab.platypus import Spacer, Table, TableStyle

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=52,
        bottomMargin=52,
        title="RoleVellum ATS report",
    )
    before, after = data["before"], data["after"]
    parts = []

    def para(value, size=10, bold=False, color="#263655", keep=False):
        style = ParagraphStyle(
            "report",
            fontName="Strong" if bold else "Body",
            fontSize=size,
            leading=size * 1.42,
            spaceAfter=6,
            textColor=colors.HexColor(color),
            keepWithNext=keep,
        )
        return Paragraph(escape(str(value)), style)

    def heading(title):
        parts.extend([Spacer(1, 8), para(title, 14, True, "#132c65", True)])

    def frame(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor("#3159ed"))
        canvas.setFont("Strong", 10)
        canvas.drawString(48, 810, "RoleVellum   /   ATS REPORT")
        canvas.setFont("Body", 9)
        canvas.drawRightString(547, 26, "Private report     /     " + str(doc.page))
        canvas.restoreState()

    parts.extend(
        [
            para(data["name"], 11, True),
            para(
                f"ATS estimate     {before['score']} to {after['score']} / 100",
                21,
                True,
            ),
            para(
                f"{after['track']} scoring. Job match {before['job_match']}% to {after['job_match']}% "
                f"({after['alignment_cap']} points). Resume quality {before['resume_quality']}% "
                f"to {after['resume_quality']}% ({100 - after['alignment_cap']} points). "
                "Employer scoring can differ."
            ),
        ]
    )
    if data.get("previous_score") is not None:
        parts.append(
            para(
                f"Recalculated using the saved job terms. Previous method scored {data['previous_score']}/100.",
                9,
            )
        )
    rows = [
        [para(t, 9, True) for t in ("Category", "Before", "After", "What we found")]
    ]
    for first, last in zip(before["categories"], after["categories"], strict=True):
        rows.append(
            [
                para(last["name"], 9, True),
                para(first["points"], 9),
                para(f"{last['points']}/{last['max']}", 9, True, "#284fc9"),
                para(last["detail"], 9),
            ]
        )
    grid = Table(rows, colWidths=[110, 51, 51, 285], repeatRows=1)
    grid.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#edf2ff")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#dbe3f1")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    parts.append(grid)
    if data.get("profile"):
        heading("Job priorities")
        for key, terms in data["profile"].items():
            if terms:
                parts.append(para(key.capitalize() + " - " + ", ".join(terms)))
    heading("Strengths")
    parts.extend(
        para(s)
        for s in after["strengths"]
        or ["No clear strengths detected in the extracted text."]
    )
    if after.get("grammar"):
        heading("Grammar and spelling")
        for flag in after["grammar"]:
            parts.append(
                para(f"Line {flag['id'] + 1} - {flag['phrase']} - {flag['message']}")
            )
    heading("Recommended edits")
    for i, item in enumerate(after["actions"], 1):
        parts.append(para(f"{i}. {item['title']}", 10, True, keep=True))
        parts.append(para(item["body"]))
        if item["ids"]:
            b = data["blocks"][item["ids"][0]]
            parts.append(para(b["section"] + " ? " + b["current"], 9, color="#536787"))
    if not after["actions"]:
        parts.append(
            para(
                "No priority issues detected. Review all claims and links before applying."
            )
        )
    heading("Job term evidence")
    for label, key in [
        ("Shown in work", "evidence"),
        ("Mentioned only", "listed"),
        ("Missing", "missing"),
    ]:
        parts.append(para(label + " ? " + (", ".join(after[key]) or "None")))
    for block in data["blocks"]:
        terms = [
            term
            for term in after["evidence"]
            if after["sources"][term][0] == block["idx"]
        ]
        if terms:
            parts.append(
                para(block["section"] + " / " + ", ".join(terms), 10, True, keep=True)
            )
            parts.append(para(block["current"], 9))
    heading("Parsing checks")
    for check in after["checks"]:
        parts.append(
            para(("Pass" if check["passed"] else "Review") + " ? " + check["name"])
        )
    parts.extend(para(w, 9) for w in data.get("warnings", []))
    doc.build(parts, onFirstPage=frame, onLaterPages=frame)
    return buf.getvalue()
