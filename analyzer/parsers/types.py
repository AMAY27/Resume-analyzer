"""Shared types returned by all parsers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

SourceFormat = Literal["pdf", "docx", "txt"]


@dataclass
class LayoutFlags:
    """Boolean signals about the resume's formatting.

    These flow into suggester.formatting to produce ATS warnings:
    real ATS parsers struggle with multi-column layouts, embedded tables,
    and content placed in headers/footers.
    """
    has_tables: bool = False
    has_multi_column: bool = False
    has_header_footer: bool = False
    has_images: bool = False


@dataclass
class ParsedDocument:
    """The output of any parser. The pipeline downstream only consumes `text`
    and `layout_flags` — the raw_pages field is kept for debugging and for
    future column-aware re-ordering work.
    """
    text: str
    source_format: SourceFormat
    layout_flags: LayoutFlags = field(default_factory=LayoutFlags)
    page_count: int = 1
    raw_pages: list[str] = field(default_factory=list)
