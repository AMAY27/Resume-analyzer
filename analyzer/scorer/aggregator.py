"""Final score aggregation.

Combines the five sub-scores into one 0–100 number using the weights
documented in the plan:

  final = 0.45 * skill_match
        + 0.20 * tfidf_cosine
        + 0.15 * title_match
        + 0.10 * experience_match
        + 0.10 * education_match

Knockouts are *not* applied as a hard 0× multiplier by default — we
expose them as warnings so the user can decide. Set `enforce_knockouts=True`
to zero the score when any knockout fails.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .education import EducationBreakdown
from .experience import ExperienceBreakdown
from .skill_match import SkillMatchBreakdown
from .tfidf import TfidfBreakdown
from .title_match import TitleMatchBreakdown


WEIGHTS = {
    "skill_match": 0.45,
    "tfidf": 0.20,
    "title": 0.15,
    "experience": 0.10,
    "education": 0.10,
}


@dataclass
class FinalScore:
    final: float                  # 0–100
    component_scores: dict[str, float]  # 0–1 per component
    weighted: dict[str, float]    # contribution to final (0–100 each)
    skill: SkillMatchBreakdown
    tfidf: TfidfBreakdown
    title: TitleMatchBreakdown
    experience: ExperienceBreakdown
    education: EducationBreakdown
    knockout_warnings: dict[str, bool] = field(default_factory=dict)
    knockout_enforced_zero: bool = False


def score_resume(
    *,
    skill: SkillMatchBreakdown,
    tfidf: TfidfBreakdown,
    title: TitleMatchBreakdown,
    experience: ExperienceBreakdown,
    education: EducationBreakdown,
    knockouts: dict[str, bool] | None = None,
    enforce_knockouts: bool = False,
) -> FinalScore:
    components = {
        "skill_match": skill.score,
        "tfidf": tfidf.score,
        "title": title.score,
        "experience": experience.score,
        "education": education.score,
    }
    weighted = {k: round(WEIGHTS[k] * v * 100, 2) for k, v in components.items()}
    final = round(sum(weighted.values()), 2)

    enforced_zero = False
    if enforce_knockouts and knockouts:
        if any(passed is False for passed in knockouts.values()):
            final = 0.0
            enforced_zero = True

    return FinalScore(
        final=final,
        component_scores=components,
        weighted=weighted,
        skill=skill,
        tfidf=tfidf,
        title=title,
        experience=experience,
        education=education,
        knockout_warnings=knockouts or {},
        knockout_enforced_zero=enforced_zero,
    )
