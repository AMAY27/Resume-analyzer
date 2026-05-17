"""Resume section segmenter.

Takes normalized resume text and splits it into canonical sections
(contact, summary, experience, education, skills, projects, ...).
Content above the first recognized heading is captured as `header`
(typically the candidate's name, email, phone).

Detection rules for a heading line:
  1. The line is short (<= 60 chars) AND
  2. After normalization it matches a canonical heading variant.

Also handles inline headings like "Skills: Python, Java, SQL" by splitting
on the colon when the prefix is a known heading.

We deliberately keep this rule-based and explainable — it's easier to debug
"why didn't my Skills section get detected?" with regex than with an ML
classifier, and the gain from a model is small at this list size.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .headings import canonical_for, normalize_heading

# A line is "heading-like" if reasonably short and not punctuation-heavy.
_MAX_HEADING_LEN = 60
_INLINE_HEADING = re.compile(r"^\s*([A-Za-z][A-Za-z &/\-]+?)\s*[:\-]\s*(.+)$")


@dataclass
class SegmentResult:
    """Output of the segmenter.

    Attributes:
      sections: canonical_key -> joined section text.
      header: content above the first recognized heading (name/contact area).
      unknown_headings: raw heading strings that didn't map to a canonical key
        (useful for the suggester's "non-standard section name" warning).
    """
    sections: dict[str, str] = field(default_factory=dict)
    header: str = ""
    unknown_headings: list[str] = field(default_factory=list)

    def get(self, key: str, default: str = "") -> str:
        return self.sections.get(key, default)


def _looks_like_inline_heading(line: str) -> tuple[str | None, str | None]:
    """If the line is 'Skills: Python, Go', return ('skills', 'Python, Go').
    Otherwise (None, None).
    """
    m = _INLINE_HEADING.match(line)
    if not m:
        return None, None
    prefix, rest = m.group(1).strip(), m.group(2).strip()
    if len(prefix) > _MAX_HEADING_LEN:
        return None, None
    canonical = canonical_for(prefix)
    if canonical:
        return canonical, rest
    return None, None


def _is_block_heading(line: str) -> tuple[str | None, str | None]:
    """Detect a standalone heading line. Returns (canonical, raw_heading) or
    (None, raw_heading) if it *looks* like a heading but isn't recognized.

    We're conservative about flagging "looks like a heading but unknown":
    we only do so for ALL-CAPS lines, which are an unambiguous heading
    signal in resumes. Title-case alone catches too many false positives
    (e.g., "Senior Software Engineer - Acme Corp" inside Experience).
    """
    stripped = line.strip()
    if not stripped or len(stripped) > _MAX_HEADING_LEN:
        return None, None
    # Avoid catching sentence fragments. A heading is mostly letters, may end in :
    if not re.match(r"^[A-Za-z][A-Za-z &/\-:\.]+\s*:?\s*$", stripped):
        return None, None
    canonical = canonical_for(stripped)
    if canonical:
        return canonical, stripped
    # Looks like an unknown heading only if it's ALL CAPS (strong signal).
    if stripped.isupper() and len(stripped) >= 4:
        return None, stripped
    return None, None


def segment_sections(text: str) -> SegmentResult:
    """Split normalized resume text into canonical sections."""
    result = SegmentResult()
    if not text:
        return result

    # current_key == None means we're still in the pre-heading header area.
    current_key: str | None = None
    buffers: dict[str, list[str]] = {}
    header_buf: list[str] = []

    for raw_line in text.splitlines():
        line = raw_line.rstrip()

        # Try inline heading first ("Skills: Python, Go").
        inline_key, inline_rest = _looks_like_inline_heading(line)
        if inline_key:
            current_key = inline_key
            buffers.setdefault(current_key, [])
            if inline_rest:
                buffers[current_key].append(inline_rest)
            continue

        # Then standalone heading.
        block_key, raw_heading = _is_block_heading(line)
        if block_key:
            current_key = block_key
            buffers.setdefault(current_key, [])
            continue
        if raw_heading and not block_key:
            # Looks like a heading but unknown — record it, treat as content.
            result.unknown_headings.append(raw_heading)

        # Regular content line.
        if current_key is None:
            header_buf.append(line)
        else:
            buffers[current_key].append(line)

    result.header = "\n".join(header_buf).strip()
    result.sections = {k: "\n".join(v).strip() for k, v in buffers.items()}
    return result
