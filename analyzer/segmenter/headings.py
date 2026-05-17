"""Heading dictionary loader and canonicalization helpers.

A heading in a resume is anything that looks like a section title — e.g.
"Work Experience", "EDUCATION", "Skills:". This module loads the canonical
heading map (data/headings.json) and exposes a fast lookup that returns the
canonical section key for a given raw heading string, or None if it doesn't
match anything.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Optional

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "headings.json"

# Strip trailing punctuation/colons and leading numbering ("1.", "I.", "•").
_LEADING_NUMBERING = re.compile(r"^\s*(?:\d+[.)]|[ivxlc]+[.)]|[•\-\*])\s*", re.IGNORECASE)
_TRAILING_PUNCT = re.compile(r"[\s:;.\-_]+$")


@lru_cache(maxsize=1)
def _load_headings() -> dict[str, str]:
    """Returns a flat {variant_lowercase: canonical_section_key} map."""
    raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    flat: dict[str, str] = {}
    for canonical, variants in raw["sections"].items():
        for variant in variants:
            flat[variant.lower().strip()] = canonical
    return flat


def normalize_heading(text: str) -> str:
    """Lowercase, strip numbering/punctuation, collapse whitespace."""
    s = _LEADING_NUMBERING.sub("", text)
    s = _TRAILING_PUNCT.sub("", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def canonical_for(text: str) -> Optional[str]:
    """Return the canonical section key for a heading line, or None."""
    if not text:
        return None
    normalized = normalize_heading(text)
    if not normalized:
        return None
    return _load_headings().get(normalized)


def all_canonical_keys() -> list[str]:
    """All canonical section keys (useful for tests/diagnostics)."""
    return sorted({v for v in _load_headings().values()})
