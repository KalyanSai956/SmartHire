"""
Structure-preserving resume extraction.

The parser retains

  * the original heading text, verbatim
  * the original order of every line (DOCX tables included, in body order)
  * sections the parser has never heard of ("Leadership", "Open Source", ...)

Each line becomes a Block; only bullets / prose inside non-locked sections are
marked rewritable. Everything else (name, contact, headings, employers, dates,
education, skills, certifications) is carried through untouched.
"""

from __future__ import annotations

import io
import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass

from backend.services.resume_rewriter.models import (
    BULLET,
    ENTRY,
    HEADER,
    HEADER_NAME,
    HEADING,
    LOCKED_SECTION_KEYS,
    PARAGRAPH,
    TEXT,
    Block,
    ResumeDocument,
    ResumeExtractionError,
)
from backend.services.resume_rewriter.report import ACTION

# ----------------------------------------------------------------------
# Heading vocabulary
# ----------------------------------------------------------------------

# Every word of a heading must come from this vocabulary for a plain
# (unformatted) line to count as a heading. That keeps sentences such as
# "Experience with Python and Go" from being mistaken for a section title.
_HEADING_WORDS = {
    "summary",
    "profile",
    "professional",
    "objective",
    "career",
    "about",
    "me",
    "overview",
    "highlights",
    "experience",
    "work",
    "employment",
    "history",
    "internship",
    "internships",
    "research",
    "projects",
    "project",
    "personal",
    "academic",
    "selected",
    "notable",
    "key",
    "open",
    "source",
    "education",
    "qualifications",
    "qualification",
    "training",
    "courses",
    "coursework",
    "skills",
    "skill",
    "technical",
    "core",
    "technologies",
    "technology",
    "tools",
    "competencies",
    "expertise",
    "languages",
    "programming",
    "frameworks",
    "certifications",
    "certification",
    "certificates",
    "certificate",
    "licenses",
    "license",
    "achievements",
    "accomplishments",
    "awards",
    "honors",
    "honours",
    "recognition",
    "publications",
    "patents",
    "leadership",
    "volunteer",
    "volunteering",
    "extracurricular",
    "activities",
    "interests",
    "hobbies",
    "references",
    "links",
    "additional",
    "other",
    "relevant",
    "declaration",
    "contact",
    "details",
    "information",
    "and",
    "of",
    "the",
    "in",
    "&",
    "/",
    "-",
    ",",
}

_SECTION_RULES = [
    # (key, regex matched against the normalised heading). First match wins.
    ("summary", r"\b(summary|objective|profile|about me|overview)\b"),
    (
        "skills",
        r"\b(skill|skills|technolog\w*|tools|competenc\w*|expertise|programming|frameworks)\b",
    ),
    ("certifications", r"\b(certificat\w*|licen[sc]e\w*)\b"),
    ("education", r"\b(education|academic|qualification\w*|coursework|courses)\b"),
    ("projects", r"\bprojects?\b"),
    ("experience", r"\b(experience|employment|work history|internships?)\b"),
    (
        "achievements",
        r"\b(achievement\w*|accomplishment\w*|awards?|honou?rs|recognition)\b",
    ),
    ("publications", r"\b(publication\w*|patents?)\b"),
    ("languages", r"\blanguages\b"),
    ("interests", r"\b(interests?|hobbies)\b"),
    ("references", r"\b(references?|declaration)\b"),
    ("links", r"\b(links|contact)\b"),
    ("activities", r"\b(leadership|volunteer\w*|extracurricular|activities)\b"),
]

_BULLET_CHARS = "•●○◦▪▫■□◆◇►▶➢➤✓✔*-–—·‣⁃"
_BULLET_RE = re.compile(rf"^\s*[{re.escape(_BULLET_CHARS)}]\s+")
_BULLET_GLUED_RE = re.compile(rf"^\s*[{re.escape('•●○◦▪▫■□◆◇►▶➢➤✓✔·‣⁃')}]\s*")

_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_DATE_RE = re.compile(
    rf"(\b{_MONTH}\s*[’']?\d{{2,4}}\b|\b(19|20)\d{{2}}\b|\bpresent\b|\bcurrent\b|\bongoing\b|\btill date\b)",
    re.IGNORECASE,
)

_DATE_RANGE_RE = re.compile(
    rf"(\b{_MONTH}\s*[’']?\d{{2,4}}|\b(19|20)\d{{2}})\s*(-|–|—|to)\s*(\b{_MONTH}\s*[’']?\d{{2,4}}|(19|20)\d{{2}}|present|current|ongoing|till date)",
    re.IGNORECASE,
)

_LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl"}
_SMALL_WORDS = {
    "of",
    "and",
    "the",
    "for",
    "in",
    "at",
    "to",
    "a",
    "an",
    "on",
    "with",
    "&",
    "&amp;",
}


@dataclass
class _RawLine:
    text: str
    style_heading: bool = False
    is_list: bool = False
    links: tuple = ()


# ----------------------------------------------------------------------
# Section classification
# ----------------------------------------------------------------------


def _norm_heading(text: str) -> str:
    t = text.strip().lower().rstrip(":|").strip()
    return re.sub(r"\s+", " ", t)


def classify_section(heading: str) -> str:
    """Map an original heading to a category key ('other' if unknown)."""
    norm = _norm_heading(heading)
    for key, pattern in _SECTION_RULES:
        if re.search(pattern, norm):
            return key
    return "other"


def _is_heading_vocab(text: str) -> bool:
    words = re.findall(r"[a-z&/]+", _norm_heading(text))
    if not words or len(words) > 6:
        return False
    return all(w in _HEADING_WORDS for w in words)


def _is_heading(line: _RawLine, *, is_first: bool, caps_custom: bool = False) -> bool:
    """
    A line is a heading if it is styled as one in Word, is made only of
    well-known heading words, or (``caps_custom``) is a short ALL-CAPS line in
    a resume whose confirmed headings are all ALL-CAPS.

    Bold alone is deliberately NOT a signal: bold company / role names are
    ubiquitous and would be mistaken for sections. When unsure, the line is
    treated as ordinary content, which is still preserved verbatim.
    """
    text = line.text.strip()
    if not text or is_first:
        return False
    if len(text) > 60 or "@" in text or text.endswith("."):
        return False
    if _BULLET_RE.match(text) or line.is_list:
        return False
    words = text.split()
    if line.style_heading and len(words) <= 8:
        return True
    if _is_heading_vocab(text):
        return True
    return bool(
        caps_custom
        and text.isupper()
        and len(words) <= 4
        and len(text) <= 40
        and not re.search(r"\d", text)
        and not _DATE_RE.search(text)
        and "," not in text
        and "|" not in text
    )


# ----------------------------------------------------------------------
# Line classification
# ----------------------------------------------------------------------


def _cap_ratio(text: str) -> float:
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    scored = []
    for w in words:
        if w.lower().strip(".,;:()") in _SMALL_WORDS:
            continue
        m = re.search(r"[A-Za-z]", w)
        if m:
            scored.append(w[m.start()].isupper())
    return (sum(scored) / len(scored)) if scored else 0.0


def _looks_like_entry(text: str) -> bool:
    """Company / role / institution / project-title / date lines."""
    words = text.split()
    if (
        _DATE_RE.search(text)
        and len(words) <= 24
        and (
            # A date alone does not make an entry ("Led the 2021 migration ...").
            # Require a date range, or entry-like capitalisation.
            _DATE_RANGE_RE.search(text)
            or _cap_ratio(text) >= 0.6
            or "\t" in text
            or "|" in text
        )
    ):
        return True
    if "\t" in text or " | " in text:
        return len(words) <= 24
    if ACTION.search(text) and len(words) >= 4:
        return False
    terminal = text.rstrip().endswith((".", "!", "?"))
    return bool(len(words) <= 14 and not terminal and _cap_ratio(text) >= 0.6)


def _strip_bullet(text: str) -> str:
    return (
        _BULLET_RE.sub("", text, count=1)
        if _BULLET_RE.match(text)
        else _BULLET_GLUED_RE.sub("", text, count=1)
    )


def _has_bullet_prefix(text: str) -> bool:
    return bool(_BULLET_RE.match(text) or _BULLET_GLUED_RE.match(text))


def _classify(lines: list[_RawLine], *, merge_wrapped: bool) -> list[Block]:
    blocks: list[Block] = []
    section = ""
    section_key = ""
    seen_heading = False

    def add(kind: str, text: str, *, rewritable: bool = False) -> None:
        blocks.append(
            Block(
                idx=len(blocks),
                kind=kind,
                text=text,
                section=section,
                section_key=section_key,
                rewritable=rewritable and not line.links,
                links=list(line.links),
            )
        )

    # Pass 1: headings confirmed by vocabulary / Word style. If they are all
    # ALL-CAPS, other short ALL-CAPS lines are accepted as custom headings.
    confirmed = [
        l for i, l in enumerate(lines) if i > 0 and _is_heading(l, is_first=False)
    ]
    caps_custom = bool(confirmed) and all(l.text.strip().isupper() for l in confirmed)

    for line in lines:
        text = re.sub(r"[ \u00a0]+", " ", line.text.replace("\u00a0", " ")).strip(" ")
        if not text.strip():
            continue
        probe = _RawLine(text, line.style_heading, line.is_list)

        if _is_heading(probe, is_first=(not blocks), caps_custom=caps_custom):
            seen_heading = True
            section = text.strip()  # verbatim, original case
            section_key = classify_section(section)
            add(HEADING, section)
            continue

        # Everything before the first heading is the header block
        # (name + contact details) and is never rewritten.
        if not seen_heading:
            add(HEADER_NAME if not blocks else HEADER, text)
            continue

        locked = section_key in LOCKED_SECTION_KEYS
        is_bullet = line.is_list or _has_bullet_prefix(text)

        if is_bullet:
            body = _strip_bullet(text).strip()
            if not body:
                continue
            add(BULLET, body, rewritable=(not locked and len(body.split()) >= 3))
            continue

        if merge_wrapped and blocks and blocks[-1].kind == ENTRY:
            prev = blocks[-1]
            if (
                line.links
                and prev.links
                and prev.links[-1][1] == line.links[0][1]
                and text == line.links[0][0]
            ):
                prev.text += " " + text
                label, url = prev.links[-1]
                prev.links[-1] = (label + " " + text, url)
                continue
            if re.fullmatch(r"(?:19|20)\d{2}", text) and re.search(
                rf"\b{_MONTH}$", prev.text, re.IGNORECASE
            ):
                prev.text += " " + text
                continue

        # -------- wrapped-line continuation (PDF only) --------
        if (
            merge_wrapped
            and blocks
            and blocks[-1].kind in (BULLET, PARAGRAPH)
            and blocks[-1].section == section
        ):
            prev = blocks[-1]
            lowercase_start = text[0].islower()
            prev_open = not prev.text.rstrip().endswith((".", "!", "?", ":", ";"))
            long_prev = len(prev.text) >= 85
            if lowercase_start or (
                prev_open
                and (
                    long_prev
                    or re.search(r"\b(?:with|using|via|including)$", prev.text)
                )
                and not _DATE_RE.search(text)
                and "|" not in text
                and (
                    _cap_ratio(text) < 0.6
                    or (
                        re.search(r"\b(?:with|using|via|including)$", prev.text)
                        and text.endswith(".")
                        and not ACTION.search(text)
                    )
                )
            ):
                prev.links.extend(line.links)
                if line.links:
                    prev.rewritable = False
                prev.text = f"{prev.text} {text}".strip()
                continue

        if locked:
            kind = (
                ENTRY
                if _DATE_RE.search(text)
                and section_key in {"education", "certifications"}
                else TEXT
            )
            add(kind, text)
            continue

        if _looks_like_entry(text):
            add(ENTRY, text)
        else:
            add(PARAGRAPH, text, rewritable=len(text.split()) >= 4)

    return blocks


# ----------------------------------------------------------------------
# DOCX
# ----------------------------------------------------------------------


def _iter_docx_paragraphs(parent_element, doc) -> Iterator:
    """Yield Paragraph objects in true body order, descending into tables
    and structured-document tags."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    for child in parent_element.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            yield Paragraph(child, doc)
        elif tag == "tbl":
            table = Table(child, doc)
            seen = set()
            for row in table.rows:
                for cell in row.cells:
                    key = cell._tc
                    if key in seen:
                        continue
                    seen.add(key)
                    yield from _iter_docx_paragraphs(cell._tc, doc)
        elif tag == "sdt":
            for sub in child.iterchildren():
                if sub.tag.rsplit("}", 1)[-1] == "sdtContent":
                    yield from _iter_docx_paragraphs(sub, doc)


def _paragraph_is_list(paragraph) -> bool:
    pPr = paragraph._p.pPr
    if pPr is not None and pPr.numPr is not None:
        return True
    style = paragraph.style
    visited = set()
    while style is not None and style.style_id not in visited:
        visited.add(style.style_id)
        if (style.name or "").lower().startswith("list"):
            return True
        props = style.element.pPr
        if props is not None and props.numPr is not None:
            return True
        style = style.base_style
    return False


def extract_docx(file_bytes: bytes) -> ResumeDocument:
    try:
        from docx import Document

        doc = Document(io.BytesIO(file_bytes))
    except Exception as exc:  # corrupt / not a real docx
        raise ResumeExtractionError(
            "The DOCX file could not be read. Try re-saving it from Word, or upload a PDF."
        ) from exc

    raw: list[_RawLine] = []
    warnings: list[str] = []

    # Contact details are often placed in the Word page header.
    header_lines: list[str] = []
    try:
        for sec in doc.sections:
            for p in [
                *_iter_docx_paragraphs(sec.header._element, doc),
                *_iter_docx_paragraphs(sec.footer._element, doc),
            ]:
                if p.text.strip():
                    header_lines.append(p.text.strip())
    except Exception as exc:
        raise ResumeExtractionError(
            "Could not preserve Word headers and footers. Please re-save the document."
        ) from exc

    body_lines: list[_RawLine] = []
    for p in _iter_docx_paragraphs(doc.element.body, doc):
        style_name = (p.style.name if p.style is not None else "") or ""
        style_heading = style_name.lower().startswith("heading")
        is_list = _paragraph_is_list(p)
        for piece in p.text.split("\n"):
            if piece.strip():
                body_lines.append(
                    _RawLine(piece, style_heading=style_heading, is_list=is_list)
                )

    body_text = {l.text.strip() for l in body_lines}
    for h in header_lines:
        if h not in body_text:
            body_text.add(h)
            raw.append(_RawLine(h))
    raw.extend(body_lines)
    for box in doc.element.body.findall(".//{*}txbxContent"):
        for para in _iter_docx_paragraphs(box, doc):
            if para.text.strip() and para.text.strip() not in body_text:
                raw.append(_RawLine(para.text.strip()))
                body_text.add(para.text.strip())
    links = [
        rel.target_ref
        for part in doc.part.package.parts
        for rel in part.rels.values()
        if rel.is_external and rel.reltype.endswith("/hyperlink")
    ]
    append_links(raw, links)

    if not raw:
        raise ResumeExtractionError("No text could be found in the DOCX file.")

    if doc.element.body.findall(".//{*}tbl"):
        warnings.append(
            "Your resume uses tables for layout. The rewritten file is a clean single-column "
            "document, which is more reliable for ATS parsing."
        )
    if doc.element.body.findall(".//{*}txbxContent"):
        warnings.append(
            "Text box content may appear at the end of the resume. "
            "Check the output for missing details."
        )

    blocks = _classify(raw, merge_wrapped=False)
    return _finish(blocks, "docx", warnings)


# ----------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------


def _normalise_pdf_bullets(text: str) -> str:
    """
    PDFs frequently encode bullets with symbol fonts. pdfplumber surfaces them
    as '(cid:127)' or as private-use characters (e.g. U+F0B7 from Word's
    Symbol font). Turn a leading one into a normal bullet and drop stray ones.
    """
    text = re.sub(
        r"^\s*(?:\u25cf|\u2023|\u25aa|\u25cb|\u2022|\u27a4|\u25b8|\u25c6|\u2043|\u2219|\u25e6|\u27a2|\u25a0|\u0095|\u25ba|\u25b6|\u2027)\s*",
        "\u2022 ",
        text,
    )
    text = re.sub(r"^\s*(?:\(cid:\d+\)|[\ue000-\uf8ff])\s*", "• ", text)
    text = re.sub(r"\(cid:\d+\)|[\ue000-\uf8ff]", "", text)
    return text


def append_links(raw, links):
    unmatched = [
        url
        for url in dict.fromkeys(links)
        if url and not any(url in line.text for line in raw)
    ]
    if unmatched:
        raw.append(_RawLine("Links", style_heading=True))
        raw.extend(_RawLine(url) for url in unmatched)


def pdf_labels(line, annotations):
    """Match annotation rectangles to visible text, retaining the original target."""
    labels = []
    for a in sorted(annotations, key=lambda a: a["x0"]):
        uri = a.get("uri")
        if not uri or not uri.lower().startswith(
            ("http://", "https://", "mailto:", "tel:")
        ):
            continue
        label = "".join(
            c["text"]
            for c in line["chars"]
            if a["x0"] <= (c["x0"] + c["x1"]) / 2 <= a["x1"]
            and a["top"] <= (c["top"] + c["bottom"]) / 2 <= a["bottom"]
        ).strip()
        if label and label not in line["text"]:
            # pdfplumber may omit space glyphs from chars but infer them in text.
            pattern = r"\s*".join(map(re.escape, "".join(label.split())))
            match = re.search(pattern, line["text"])
            label = match[0] if match else ""
        if label:
            labels.append((label, uri))
    return tuple(labels)


def extract_pdf(file_bytes: bytes) -> ResumeDocument:
    try:
        import pdfplumber
    except ImportError as exc:  # pragma: no cover
        raise ResumeExtractionError(
            "PDF support is not available on this server."
        ) from exc

    raw: list[_RawLine] = []
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            if not pdf.pages:
                raise ResumeExtractionError("The PDF has no pages.")
            links = []
            for page in pdf.pages:
                links.extend(a.get("uri") for a in page.hyperlinks)
                if not page.chars:
                    raise ResumeExtractionError(
                        "A page has no readable text. Please upload a text-based file."
                    )
                for ln in page.extract_text_lines(return_chars=True, strip=True):
                    text = ln.get("text", "")
                    for lig, rep in _LIGATURES.items():
                        text = text.replace(lig, rep)
                    text = unicodedata.normalize("NFC", text)
                    text = _normalise_pdf_bullets(text)
                    if text.strip():
                        raw.append(
                            _RawLine(text, links=pdf_labels(ln, page.hyperlinks))
                        )
                page.close()
    except ResumeExtractionError:
        raise
    except Exception as exc:
        raise ResumeExtractionError(
            "The PDF could not be read. It may be corrupted or password-protected."
        ) from exc

    if not raw:
        raise ResumeExtractionError(
            "No selectable text was found in the PDF. Scanned or image-only resumes are not supported."
        )

    warnings = [
        (
            "PDF layout is reconstructed from text positions, so line grouping can be imperfect. "
            "Uploading the original DOCX gives the most faithful result."
        )
    ]
    mapped = {uri for line in raw for _, uri in line.links}
    append_links(raw, [url for url in links if url not in mapped])
    blocks = _classify(raw, merge_wrapped=True)
    return _finish(blocks, "pdf", warnings)


# ----------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------


def _finish(blocks: list[Block], source: str, warnings: list[str]) -> ResumeDocument:
    if not blocks:
        raise ResumeExtractionError("The resume appears to be empty.")
    if not any(b.kind == HEADING for b in blocks):
        warnings.append(
            "No section headings were detected, so nothing could be rewritten safely. "
            "Make sure sections such as Experience and Education have their own heading lines."
        )
        for b in blocks:
            b.rewritable = False
    return ResumeDocument(blocks=blocks, source_type=source, warnings=warnings)


def extract_document(file_bytes: bytes, filename: str) -> ResumeDocument:
    name = (filename or "").lower()
    if name.endswith(".docx"):
        return extract_docx(file_bytes)
    if name.endswith(".pdf"):
        return extract_pdf(file_bytes)
    raise ResumeExtractionError("Unsupported file type. Upload a PDF or DOCX file.")
