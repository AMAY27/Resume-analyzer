"""Formatting / ATS-hostile-layout warnings.

Real ATS parsers consistently struggle with:
  - Tables (cell text is often serialized out-of-order).
  - Two-column layouts (left-column dates can be glued to right-column bullets).
  - Headers/footers (contact info often gets dropped because parsers skip
    repeating header text).
  - Inline images (resumes-as-images get OCR'd, badly).
  - Non-standard section headings (the segmenter can't bucket the content,
    so its skills/experience don't count toward those scores).
"""

from __future__ import annotations

from ..parsers.types import LayoutFlags
from ..segmenter.section_classifier import SegmentResult
from .types import Suggestion


def check_formatting(
    flags: LayoutFlags,
    segments: SegmentResult,
) -> list[Suggestion]:
    out: list[Suggestion] = []

    if flags.has_tables:
        out.append(Suggestion(
            category="formatting",
            severity="warning",
            message=(
                "Your resume contains tables. Many ATS parsers serialize table "
                "cells in unpredictable order, which can scramble your skills "
                "or experience. Replace tables with simple line-by-line lists."
            ),
        ))
    if flags.has_multi_column:
        out.append(Suggestion(
            category="formatting",
            severity="warning",
            message=(
                "Your resume uses a multi-column layout. ATS parsers often read "
                "columns out of order, gluing left-column dates to right-column "
                "bullets. A single-column layout is the safest format."
            ),
        ))
    if flags.has_header_footer:
        out.append(Suggestion(
            category="formatting",
            severity="info",
            message=(
                "Your resume uses page headers/footers. Some ATS strip them entirely, "
                "so any contact info or name placed there may be lost. Keep critical "
                "info in the main body."
            ),
        ))
    if flags.has_images:
        out.append(Suggestion(
            category="formatting",
            severity="info",
            message=(
                "Your resume contains images. ATS parsers can't read image text. "
                "If your resume is image-only (a scan or graphic), it will likely "
                "score near 0 with most ATS regardless of content."
            ),
        ))

    if segments.unknown_headings:
        out.append(Suggestion(
            category="section",
            severity="warning",
            message=(
                f"These headings weren't recognized as standard sections and their "
                f"content may not count toward category scores: "
                + ", ".join(segments.unknown_headings[:5])
                + (" …" if len(segments.unknown_headings) > 5 else "")
                + ". Use standard names: Summary, Experience, Education, Skills, "
                "Projects, Certifications."
            ),
            detail={"unknown": segments.unknown_headings},
        ))

    # Critical section presence checks.
    required_sections = ["experience", "skills"]
    missing_sections = [s for s in required_sections if s not in segments.sections]
    if missing_sections:
        out.append(Suggestion(
            category="section",
            severity="critical",
            message=(
                "Your resume is missing standard section(s): "
                + ", ".join(missing_sections)
                + ". ATS will likely not be able to score skill or experience "
                "matches if these sections aren't present with their canonical names."
            ),
            detail={"missing": missing_sections},
        ))

    return out
