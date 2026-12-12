"""Text normalization and cleaning utilities for extracted PDF pages."""

from __future__ import annotations

import re
import unicodedata

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HYPHEN_LINEBREAK_RE = re.compile(r"([A-Za-z])-\n([a-z])")
_HORIZONTAL_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def clean_extracted_text(text: str) -> str:
    """Clean PDF extraction artifacts while preserving paragraph and table structure."""
    if not text:
        return ""

    # Normalize ligatures (e.g., ﬁ -> fi) and compatibility glyphs
    cleaned = unicodedata.normalize("NFKC", text)

    # Normalize line endings
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")

    # Strip non-printable control characters while preserving tabs and newlines
    cleaned = _CONTROL_CHARS_RE.sub("", cleaned)

    # Re-join words split across PDF line wraps with trailing hyphens
    cleaned = _HYPHEN_LINEBREAK_RE.sub(r"\1\2", cleaned)

    # Collapse repeated spaces/tabs per line without collapsing paragraphs
    lines = [_HORIZONTAL_SPACE_RE.sub(" ", line).strip() for line in cleaned.split("\n")]
    cleaned = "\n".join(lines)

    # Collapse 3+ consecutive newlines down to paragraph break
    cleaned = _MULTI_NEWLINE_RE.sub("\n\n", cleaned)

    return cleaned.strip()
