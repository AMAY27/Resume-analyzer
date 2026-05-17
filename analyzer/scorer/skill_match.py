"""Skill-match scoring.

Formula:
    skill_score = 0.7 * (|required ∩ resume| / |required|)
                + 0.3 * (|preferred ∩ resume| / |preferred|)

Edge cases:
  - No required skills in JD: required component = 1.0 (perfect, since
    nothing was required). This is rare in real JDs.
  - No preferred skills in JD: full weight on required.
  - Bonus: skills mentioned in *both* the resume's Skills section AND in
    bullet points get a small +5% bonus on this score (capped at 1.0),
    because "demonstrated" skills are stronger evidence than listed ones.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SkillMatchBreakdown:
    score: float
    required_matched: list[str] = field(default_factory=list)
    required_missing: list[str] = field(default_factory=list)
    preferred_matched: list[str] = field(default_factory=list)
    preferred_missing: list[str] = field(default_factory=list)
    demonstrated_bonus_applied: bool = False


def score_skill_match(
    *,
    required_skills: list[str],
    preferred_skills: list[str],
    resume_skills_all: list[str],
    resume_skills_in_skills_section: list[str] | None = None,
    resume_skills_in_bullets: list[str] | None = None,
) -> SkillMatchBreakdown:
    resume_set = set(resume_skills_all)
    req_set = set(required_skills)
    pref_set = set(preferred_skills)

    req_matched = sorted(req_set & resume_set)
    req_missing = sorted(req_set - resume_set)
    pref_matched = sorted(pref_set & resume_set)
    pref_missing = sorted(pref_set - resume_set)

    if req_set:
        req_score = len(req_matched) / len(req_set)
    else:
        req_score = 1.0

    if pref_set:
        pref_score = len(pref_matched) / len(pref_set)
        score = 0.7 * req_score + 0.3 * pref_score
    else:
        score = req_score

    # Demonstrated-skill bonus.
    bonus_applied = False
    if resume_skills_in_skills_section and resume_skills_in_bullets:
        skills_set = set(resume_skills_in_skills_section)
        bullets_set = set(resume_skills_in_bullets)
        demonstrated = skills_set & bullets_set & (req_set | pref_set)
        if demonstrated:
            score = min(1.0, score * 1.05)
            bonus_applied = True

    return SkillMatchBreakdown(
        score=round(score, 4),
        required_matched=req_matched,
        required_missing=req_missing,
        preferred_matched=pref_matched,
        preferred_missing=pref_missing,
        demonstrated_bonus_applied=bonus_applied,
    )
