"""Split a Markdown manuscript into chapters of plain spoken paragraphs.

What gets read aloud:
  - headings (with their leading section numbers removed)
  - paragraphs and list items, with Markdown formatting stripped
  - link text, without the URL

What gets skipped, because it does not work as audio:
  - code blocks, tables, images, HTML tags and horizontal rules
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .normalize import normalize


@dataclass
class Item:
    kind: str  # "heading" or "text"
    text: str


@dataclass
class Chapter:
    number: int
    title: str
    items: list[Item] = field(default_factory=list)

    @property
    def slug(self) -> str:
        words = re.sub(r"[^a-z0-9]+", "-", self.title.lower()).strip("-")
        return f"{self.number:02d}-{words[:48].rstrip('-') or 'chapter'}"


_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_SECTION_NUMBER = re.compile(r"^(?:Chapter\s+)?\d+(?:\.\d+)*[.:)]?\s+", re.IGNORECASE)
_LIST_MARKER = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?")
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_HTML = re.compile(r"<[^>]+>")
_EMPHASIS = re.compile(r"(\*\*|__|\*|_|`|~~)(.+?)\1")
_RULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")


def strip_inline(text: str) -> str:
    """Remove inline Markdown and keep the words."""
    text = _IMAGE.sub("", text)
    text = _LINK.sub(r"\1", text)
    text = _HTML.sub("", text)
    previous = None
    while previous != text:  # nested emphasis such as ***word***
        previous = text
        text = _EMPHASIS.sub(r"\2", text)
    return text.strip()


def clean_heading(text: str) -> str:
    return _SECTION_NUMBER.sub("", strip_inline(text)).strip()


def _ensure_stop(text: str) -> str:
    # A heading or list item without a final stop runs into the next one.
    return text if text[-1:] in ".!?:;" else text + "."


def parse(markdown: str, split_level: int = 1, lexicon: dict[str, str] | None = None) -> list[Chapter]:
    """Return chapters, starting a new one at each heading of split_level."""
    chapters: list[Chapter] = []
    paragraph: list[str] = []
    in_code = False

    def current() -> Chapter:
        if not chapters:
            chapters.append(Chapter(1, "Opening"))
        return chapters[-1]

    def flush() -> None:
        if paragraph:
            text = normalize(" ".join(paragraph), lexicon)
            if text:
                current().items.append(Item("text", _ensure_stop(text)))
            paragraph.clear()

    for line in markdown.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            flush()
            in_code = not in_code
            continue
        if in_code:
            continue
        stripped = line.strip()
        if not stripped or _RULE.match(stripped):
            flush()
            continue
        if stripped.startswith("|") or stripped.startswith(">") and stripped[1:].strip().startswith("|"):
            flush()  # table rows are skipped
            continue
        heading = _HEADING.match(stripped)
        if heading:
            flush()
            level, title = len(heading.group(1)), clean_heading(heading.group(2))
            if not title:
                continue
            if level <= split_level:
                chapters.append(Chapter(len(chapters) + 1, title))
            spoken = normalize(title, lexicon)
            current().items.append(Item("heading", _ensure_stop(spoken)))
            continue
        if _LIST_MARKER.match(line):
            flush()
            paragraph.append(strip_inline(_LIST_MARKER.sub("", line)))
            flush()  # each list item is its own sentence
            continue
        paragraph.append(strip_inline(stripped.lstrip("> ")))
    flush()
    return [c for c in chapters if c.items]
