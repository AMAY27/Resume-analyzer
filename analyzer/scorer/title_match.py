"""Title-match scoring.

Two-stage:
  Stage 1: Strip seniority modifiers and expand abbreviations
           ("Sr. SWE" -> "senior software engineer").
  Stage 2: Compare normalized resume title vs JD target title:
           - exact match -> 1.0
           - else, rapidfuzz token_set_ratio / 100.

We also compute a seniority delta. If the JD asks for "Senior" and the
resume is at "Junior", we reduce the score; if the resume is more senior,
we DON'T penalize (overqualified is still a fit by most ATS rules).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

from rapidfuzz import fuzz

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "titles.json"


@dataclass
class TitleMatchBreakdown:
    score: float
    resume_title: Optional[str]
    jd_title: Optional[str]
    normalized_resume: Optional[str]
    normalized_jd: Optional[str]
    seniority_resume: int
    seniority_jd: int


@lru_cache(maxsize=1)
def _load_title_data() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def _strip_and_expand(title: str) -> tuple[str, int]:
    """Lower, expand abbreviations, strip seniority modifier.
    Returns (clean_title, seniority_level)."""
    data = _load_title_data()
    seniority_map = data["seniority_modifiers"]
    abbrev_map = data["abbreviation_expansions"]

    t = title.strip().lower()
    # Expand abbreviations as whole words.
    for abbr, expanded in abbrev_map.items():
        t = re.sub(rf"\b{re.escape(abbr)}\b", expanded, t)

    # Find seniority modifier — take the highest if multiple appear.
    seniority = 3  # mid-level default
    for mod, level in seniority_map.items():
        if re.search(rf"\b{re.escape(mod)}\b", t):
            seniority = max(seniority, level) if level > 3 else seniority
            if level <= 3:
                seniority = level
            t = re.sub(rf"\b{re.escape(mod)}\b", "", t).strip()
    t = re.sub(r"\s+", " ", t).strip()
    return t, seniority


def score_title_match(
    resume_title: Optional[str],
    jd_target_title: Optional[str],
) -> TitleMatchBreakdown:
    if not resume_title or not jd_target_title:
        return TitleMatchBreakdown(
            score=0.5 if (resume_title or jd_target_title) else 0.0,
            resume_title=resume_title,
            jd_title=jd_target_title,
            normalized_resume=None,
            normalized_jd=None,
            seniority_resume=0,
            seniority_jd=0,
        )

    rn, rsen = _strip_and_expand(resume_title)
    jn, jsen = _strip_and_expand(jd_target_title)

    if rn == jn:
        base = 1.0
    else:
        base = fuzz.token_set_ratio(rn, jn) / 100.0

    # Seniority penalty if resume is BELOW jd's required level.
    if rsen < jsen:
        gap = jsen - rsen
        base *= max(0.5, 1.0 - 0.15 * gap)
    # No penalty for over-seniority.

    return TitleMatchBreakdown(
        score=round(base, 4),
        resume_title=resume_title,
        jd_title=jd_target_title,
        normalized_resume=rn,
        normalized_jd=jn,
        seniority_resume=rsen,
        seniority_jd=jsen,
    )
