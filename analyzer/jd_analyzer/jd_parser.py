"""Job description parser.

The JD goes through nearly the same pipeline as the resume, but with two
differences:
  1. JDs split skills into REQUIRED vs PREFERRED — important because we
     weight them differently in the scorer (0.7 vs 0.3).
  2. We extract a *target title* (what the role is called) and a
     *years requirement* (e.g., "5+ years of Python") for the experience
     scorer.

The split is detected via section headings inside the JD, similar to how
the resume segmenter works:
  REQUIRED bucket: "requirements", "required", "must have", "qualifications",
                   "minimum qualifications", "what you'll need"
  PREFERRED bucket: "preferred", "nice to have", "bonus", "plus",
                    "preferred qualifications"

If no headings are found at all (short or unstructured JD), everything goes
into REQUIRED so we don't silently drop signal.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from ..extractor.entities import _extract_degree  # reuse logic
from ..extractor.skills import extract_skills

_REQUIRED_HEADS = [
    "requirements", "required", "must have", "must-have", "qualifications",
    "minimum qualifications", "what you'll need", "what you need",
    "basic qualifications", "essential",
]
_PREFERRED_HEADS = [
    "preferred", "preferred qualifications", "nice to have", "nice-to-have",
    "bonus", "bonus points", "plus", "preferred experience",
    "we'd love if you have",
]

_HEADING_LINE = re.compile(r"^\s*([A-Za-z][A-Za-z'\- ]+?)\s*:?\s*$")
_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:to\s*\d{1,2}\s*)?(?:year|yr)s?", re.IGNORECASE)
_TITLE_HEAD = re.compile(
    r"^\s*(?:job\s+title|role|position|title)\s*[:\-]\s*(.+)$",
    re.IGNORECASE,
)


@dataclass
class JDAnalysis:
    target_title: Optional[str] = None
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    years_required: Optional[int] = None
    degree_required_level: int = 0
    degree_required_raw: Optional[str] = None
    required_text: str = ""
    preferred_text: str = ""
    raw_text: str = ""

    def all_skills(self) -> set[str]:
        return set(self.required_skills) | set(self.preferred_skills)


def _classify_heading(line: str) -> Optional[str]:
    m = _HEADING_LINE.match(line)
    if not m:
        return None
    h = m.group(1).strip().lower()
    if any(h == r or h.startswith(r) for r in _REQUIRED_HEADS):
        return "required"
    if any(h == p or h.startswith(p) for p in _PREFERRED_HEADS):
        return "preferred"
    return None


def _detect_target_title(text: str) -> Optional[str]:
    """First non-empty line is often the title; fall back to a 'Title:' line."""
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = _TITLE_HEAD.match(line)
        if m:
            return m.group(1).strip()
        # First non-empty line — accept if reasonably title-like.
        if len(line) <= 80 and re.search(r"[A-Z]", line):
            return line
        break
    return None


def _detect_years(text: str) -> Optional[int]:
    """Take the LARGEST years number mentioned in the text — usually the
    most stringent requirement.
    """
    matches = [int(m.group(1)) for m in _YEARS.finditer(text)]
    return max(matches) if matches else None


def parse_jd(text: str) -> JDAnalysis:
    """Parse a JD into a structured form for the scorer."""
    analysis = JDAnalysis(raw_text=text or "")
    if not text:
        return analysis

    analysis.target_title = _detect_target_title(text)

    # Bucket lines into required / preferred / other (default required).
    current = "required"
    buckets: dict[str, list[str]] = {"required": [], "preferred": [], "other": []}
    saw_heading = False
    for line in text.splitlines():
        head = _classify_heading(line)
        if head:
            current = head
            saw_heading = True
            continue
        buckets[current].append(line)

    # If we never saw a heading, everything goes to required.
    if not saw_heading:
        buckets["required"] = text.splitlines()
        buckets["preferred"] = []

    analysis.required_text = "\n".join(buckets["required"]).strip()
    analysis.preferred_text = "\n".join(buckets["preferred"]).strip()

    req_skills = extract_skills(analysis.required_text)
    pref_skills = extract_skills(analysis.preferred_text)
    analysis.required_skills = req_skills.canonical_skills
    # Don't double-count: if a skill is in required, drop it from preferred.
    req_set = set(analysis.required_skills)
    analysis.preferred_skills = [s for s in pref_skills.canonical_skills if s not in req_set]

    analysis.years_required = _detect_years(text)
    analysis.degree_required_level, analysis.degree_required_raw = _extract_degree(text)

    return analysis
