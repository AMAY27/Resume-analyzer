"""PDF parser built on pdfplumber.

Two responsibilities:
  1. Extract text in the correct reading order (handling two-column resumes).
  2. Surface layout signals (tables, multi-column, header/footer) so the
     suggester can warn the user about ATS-hostile formatting.

Why pdfplumber over pdfminer.six: pdfplumber gives us word-level bounding
boxes cheaply, which is what we need to detect column layouts and tables
without a separate layout-analysis pass.
"""

from __future__ import annotations

from pathlib import Path
from typing import Union

import pdfplumber

from .text_normalizer import normalize_text
from .types import LayoutFlags, ParsedDocument


def _detect_two_column(words: list[dict], page_width: float) -> bool:
    """Heuristic: bucket word x0 positions into left half and right half.
    If both buckets are populated (>= 15% of words each), the page is likely
    two-column. Threshold chosen to avoid flagging a sidebar of dates.
    """
    if not words or page_width <= 0:
        return False
    midpoint = page_width / 2.0
    left = sum(1 for w in words if w["x0"] < midpoint - 20)
    right = sum(1 for w in words if w["x0"] > midpoint + 20)
    total = len(words)
    if total < 30:  # too sparse to judge
        return False
    return (left / total) >= 0.15 and (right / total) >= 0.15


def _extract_page_text_two_column(words: list[dict], page_width: float) -> str:
    """Reorder words into left-column-first reading order, then right."""
    midpoint = page_width / 2.0
    left = [w for w in words if w["x0"] < midpoint]
    right = [w for w in words if w["x0"] >= midpoint]
    left.sort(key=lambda w: (round(w["top"], 1), w["x0"]))
    right.sort(key=lambda w: (round(w["top"], 1), w["x0"]))

    def _join(ws: list[dict]) -> str:
        lines: list[list[str]] = []
        current_top = None
        for w in ws:
            top = round(w["top"], 1)
            if current_top is None or abs(top - current_top) > 3:
                lines.append([w["text"]])
                current_top = top
            else:
                lines[-1].append(w["text"])
        return "\n".join(" ".join(line) for line in lines)

    return _join(left) + "\n\n" + _join(right)


def parse_pdf(path: Union[str, Path]) -> ParsedDocument:
    path = Path(path)
    flags = LayoutFlags()
    page_texts: list[str] = []

    with pdfplumber.open(path) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            # Tables: pdfplumber's find_tables uses ruled-line detection.
            try:
                tables = page.find_tables()
                if tables:
                    flags.has_tables = True
            except Exception:
                pass

            # Images on the page.
            if getattr(page, "images", None):
                flags.has_images = True

            # Words for layout analysis.
            try:
                words = page.extract_words(keep_blank_chars=False, use_text_flow=True)
            except Exception:
                words = []

            two_col = _detect_two_column(words, page.width or 0)
            if two_col:
                flags.has_multi_column = True
                page_text = _extract_page_text_two_column(words, page.width)
            else:
                page_text = page.extract_text() or ""

            page_texts.append(page_text)

    full_text = "\n\n".join(page_texts)
    return ParsedDocument(
        text=normalize_text(full_text),
        source_format="pdf",
        layout_flags=flags,
        page_count=page_count,
        raw_pages=page_texts,
    )
