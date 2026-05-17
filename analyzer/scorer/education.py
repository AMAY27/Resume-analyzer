"""Education-level scoring.

We compare numeric degree levels (HS=1, Associate=2, Bachelor=3, Master=4,
PhD=5). A resume that meets or exceeds the JD requirement scores 1.0.

  score = min(resume_level / required_level, 1.0)

If the JD doesn't specify a degree, score = 1.0 (no signal).
If the resume has no degree but JD requires one, score = 0.0.

Note: we do NOT penalize over-education (a PhD applying to a BS-required
role still scores 1.0 here). Field-of-study match is left for a later
enhancement.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class EducationBreakdown:
    score: float
    resume_level: int
    required_level: int


def score_education(resume_level: int, required_level: int) -> EducationBreakdown:
    if required_level <= 0:
        return EducationBreakdown(score=1.0, resume_level=resume_level, required_level=required_level)
    if resume_level <= 0:
        return EducationBreakdown(score=0.0, resume_level=resume_level, required_level=required_level)
    ratio = min(resume_level / required_level, 1.0)
    return EducationBreakdown(
        score=round(ratio, 4),
        resume_level=resume_level,
        required_level=required_level,
    )
