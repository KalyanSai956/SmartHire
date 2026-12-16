"""Source blocks and extraction errors shared by the rewrite pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field

# Block kinds
HEADER_NAME = "header_name"  # first line of the document (candidate name)
HEADER = "header"  # contact lines before the first section heading
HEADING = "heading"  # section heading, original text preserved
ENTRY = "entry"  # company / role / date / institution / project title lines
BULLET = "bullet"  # list item
PARAGRAPH = "paragraph"  # prose line (summary, unbulleted description)
TEXT = "text"  # plain line in a locked section (e.g. skills rows)

# Sections whose content is never sent to the model.
LOCKED_SECTION_KEYS = {
    "education",
    "skills",
    "certifications",
    "publications",
    "languages",
    "interests",
    "references",
    "links",
}


@dataclass
class Block:
    idx: int
    kind: str
    text: str
    section: str = ""  # original heading text ("" before first heading)
    section_key: str = ""  # normalised category (summary, experience, ...)
    rewritable: bool = False
    links: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class ResumeDocument:
    blocks: list[Block]
    source_type: str  # "docx" | "pdf"
    warnings: list[str] = field(default_factory=list)

    def full_text(self) -> str:
        return "\n".join(b.text for b in self.blocks)

    def headings(self) -> list[str]:
        return [b.text for b in self.blocks if b.kind == HEADING]

    def rewritable_blocks(self) -> list[Block]:
        return [b for b in self.blocks if b.rewritable]


class ResumeRewriteError(Exception):
    """Base class. Messages are safe to show to end users."""


class ResumeExtractionError(ResumeRewriteError):
    pass
