"""Years-of-experience scoring.

Compare resume total years (from dates.total_years on the experience
section) against the JD's stated requirement.

  score = min(resume_years / required_years, 1.0)

Edge cases:
  - JD doesn't specify years: score = 1.0 (no penalty, no signal).
  - Resume has 0 years detected (parsing failure or new grad): score = 0
    if JD required years > 0, else 1.0.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class ExperienceBreakdown:
    score: float
    resume_years: float
    required_years: Optional[int]


def score_experience(resume_years: float, required_years: Optional[int]) -> ExperienceBreakdown:
    if required_years is None or required_years <= 0:
        return ExperienceBreakdown(score=1.0, resume_years=resume_years, required_years=required_years)
    if resume_years <= 0:
        return ExperienceBreakdown(score=0.0, resume_years=resume_years, required_years=required_years)
    ratio = min(resume_years / required_years, 1.0)
    return ExperienceBreakdown(
        score=round(ratio, 4),
        resume_years=resume_years,
        required_years=required_years,
    )
