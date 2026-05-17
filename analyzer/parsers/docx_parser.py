"""DOCX parser built on python-docx.

python-docx exposes a hierarchical document model: paragraphs, tables,
sections (with headers/footers). We walk the body in order, preserving
paragraph boundaries, and collect formatting signals along the way.

Note on tables: in DOCX, "Skills" sections are often laid out as tables
(2-column grids). We extract the text but raise `has_tables` so the
suggester can warn the user, because real ATS parsers serialize tables in
unpredictable order.
"""

from __future__ import annotations

from pathlib import Path
from typing import Union

from docx import Document
from docx.document import Document as DocumentObject
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

from .text_normalizer import normalize_text
from .types import LayoutFlags, ParsedDocument


def _iter_block_items(parent: DocumentObject):
    """Yield Paragraph and Table objects in document order.

    python-docx doesn't expose this directly, so we walk the underlying XML.
    """
    body = parent.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, parent)
        elif child.tag == qn("w:tbl"):
            yield Table(child, parent)


def _table_to_text(table: Table) -> str:
    lines: list[str] = []
    for row in table.rows:
        cells = [cell.text.strip() for cell in row.cells]
        # Dedupe consecutive duplicates (merged cells render the same text twice).
        deduped: list[str] = []
        for c in cells:
            if not deduped or deduped[-1] != c:
                deduped.append(c)
        lines.append(" | ".join(deduped))
    return "\n".join(lines)


def parse_docx(path: Union[str, Path]) -> ParsedDocument:
    path = Path(path)
    doc = Document(str(path))
    flags = LayoutFlags()
    pieces: list[str] = []

    for block in _iter_block_items(doc):
        if isinstance(block, Paragraph):
            text = block.text
            if text.strip():
                pieces.append(text)
        elif isinstance(block, Table):
            flags.has_tables = True
            pieces.append(_table_to_text(block))

    # Headers/footers
    for section in doc.sections:
        for src in (section.header, section.footer):
            for para in src.paragraphs:
                if para.text.strip():
                    flags.has_header_footer = True
                    break
            if flags.has_header_footer:
                break

    # Inline images: detect via doc.inline_shapes.
    if doc.inline_shapes and len(doc.inline_shapes) > 0:
        flags.has_images = True

    full_text = "\n".join(pieces)
    return ParsedDocument(
        text=normalize_text(full_text),
        source_format="docx",
        layout_flags=flags,
        page_count=1,
        raw_pages=[full_text],
    )
