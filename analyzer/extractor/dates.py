"""Date-range extraction and total-years-of-experience calculation.

Why this matters for ATS scoring: the JD often says "5+ years of experience"
and the resume often phrases this as date ranges like:

  Jan 2020 - Present
  March 2018 - August 2021
  2019 – 2023
  06/2017 to 11/2019

We need to:
  1. Find every range in the Experience section.
  2. Parse to (start, end) datetime pairs (Present == today).
  3. Merge overlapping ranges (someone with two concurrent jobs shouldn't
     get double-counted).
  4. Sum the merged durations.

We deliberately use dateparser (not parsedatetime or arrow) because it
handles month abbreviations, multi-locale formats, and "Present" well.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

import dateparser

# Capture pattern for "<start_token> - <end_token>".
# Tokens are loose: month + year, year only, or "Present"/"Current".
_RANGE_PATTERN = re.compile(
    r"""
    (?P<start>
        (?:[A-Za-z]{3,9}\.?\s+\d{4}) |   # Jan 2020 / January 2020
        (?:\d{1,2}/\d{4}) |              # 01/2020
        (?:\d{4})                        # 2020
    )
    \s*(?:-|–|—|to|through)\s*
    (?P<end>
        (?:[A-Za-z]{3,9}\.?\s+\d{4}) |
        (?:\d{1,2}/\d{4}) |
        (?:\d{4}) |
        Present | Current | Now | Today
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


@dataclass
class DateRange:
    start: date
    end: date
    raw: str

    @property
    def years(self) -> float:
        days = (self.end - self.start).days
        return max(days, 0) / 365.25


def _parse_token(token: str, default_end: bool = False) -> Optional[date]:
    t = token.strip().lower()
    if t in {"present", "current", "now", "today"}:
        return date.today()
    parsed = dateparser.parse(
        token,
        settings={
            "PREFER_DAY_OF_MONTH": "first" if not default_end else "last",
            "RETURN_AS_TIMEZONE_AWARE": False,
        },
    )
    if isinstance(parsed, datetime):
        return parsed.date()
    return None


def extract_date_ranges(text: str) -> list[DateRange]:
    """Find every date range in the text. Order-preserving."""
    ranges: list[DateRange] = []
    if not text:
        return ranges
    for m in _RANGE_PATTERN.finditer(text):
        start = _parse_token(m.group("start"))
        end = _parse_token(m.group("end"), default_end=True)
        if start and end and end >= start:
            ranges.append(DateRange(start=start, end=end, raw=m.group(0)))
    return ranges


def _merge_overlapping(ranges: list[DateRange]) -> list[DateRange]:
    if not ranges:
        return []
    sorted_r = sorted(ranges, key=lambda r: r.start)
    merged: list[DateRange] = [sorted_r[0]]
    for r in sorted_r[1:]:
        last = merged[-1]
        if r.start <= last.end:
            if r.end > last.end:
                merged[-1] = DateRange(start=last.start, end=r.end, raw=last.raw + " ∪ " + r.raw)
        else:
            merged.append(r)
    return merged


def total_years(ranges: list[DateRange]) -> float:
    """Sum non-overlapping merged ranges."""
    return round(sum(r.years for r in _merge_overlapping(ranges)), 2)
