"""Content-gap suggestions (skills, title, years, degree).

Driven entirely off the score breakdowns — we don't re-analyze the text.
"""

from __future__ import annotations

from typing import Iterable

from ..jd_analyzer.knockout import KnockoutFindings
from ..scorer.aggregator import FinalScore
from .types import Suggestion


def _missing_skill_suggestion(
    missing: Iterable[str],
    required: bool,
) -> list[Suggestion]:
    missing = list(missing)
    if not missing:
        return []
    severity = "critical" if required else "warning"
    cat = "missing_required_skill" if required else "missing_preferred_skill"
    bucket = "required" if required else "preferred"
    msg = (
        f"The JD's {bucket} skills include {len(missing)} you don't surface in your resume: "
        + ", ".join(missing[:10])
        + ("…" if len(missing) > 10 else "")
        + ". Add these (if you have them) to your Skills section AND demonstrate at least one in a bullet."
    )
    return [Suggestion(category=cat, severity=severity, message=msg, detail={"skills": missing})]


def find_gaps(
    score: FinalScore,
    knockouts: KnockoutFindings,
) -> list[Suggestion]:
    out: list[Suggestion] = []

    out.extend(_missing_skill_suggestion(score.skill.required_missing, required=True))
    out.extend(_missing_skill_suggestion(score.skill.preferred_missing, required=False))

    # Title gap
    t = score.title
    if t.jd_title and t.resume_title:
        if t.score < 0.6:
            out.append(Suggestion(
                category="title_gap",
                severity="warning",
                message=(
                    f"Your most recent title '{t.resume_title}' doesn't closely match "
                    f"the JD's target '{t.jd_title}'. Consider rephrasing your current "
                    f"title to better mirror the target (if accurate)."
                ),
                detail={"resume_title": t.resume_title, "jd_title": t.jd_title, "score": t.score},
            ))
        if t.seniority_resume < t.seniority_jd:
            out.append(Suggestion(
                category="title_gap",
                severity="info",
                message=(
                    f"The JD calls for seniority level {t.seniority_jd}, your most recent "
                    f"title reads at level {t.seniority_resume}. Recruiters often filter on this — "
                    f"if you have scope/impact to justify a 'Senior' or 'Lead' framing, use it."
                ),
            ))

    # Experience gap
    e = score.experience
    if e.required_years and e.resume_years < e.required_years:
        gap = e.required_years - e.resume_years
        out.append(Suggestion(
            category="experience_gap",
            severity="warning" if gap > 1 else "info",
            message=(
                f"JD asks for {e.required_years}+ years; your detected experience is "
                f"~{e.resume_years} years. If you have unlisted relevant work (consulting, "
                f"internships, OSS), surface it in Experience with clear date ranges."
            ),
        ))

    # Education gap
    ed = score.education
    if ed.required_level and ed.resume_level < ed.required_level:
        out.append(Suggestion(
            category="education_gap",
            severity="warning",
            message=(
                f"JD requires a higher degree level ({ed.required_level}) than the resume "
                f"shows ({ed.resume_level}). If equivalent work experience qualifies, note it "
                f"explicitly in Education or Summary."
            ),
        ))

    # Knockouts
    for rule, raw_matches in knockouts.detected.items():
        passed = score.knockout_warnings.get(rule, False)
        if passed:
            continue
        msg = {
            "work_authorization": "JD states a work-authorization requirement. "
                                  "Your resume doesn't make your status explicit. "
                                  "Add a one-line authorization statement if applicable.",
            "security_clearance": "JD requires a security clearance. "
                                  "Your resume doesn't mention clearance status. "
                                  "If you have one, list it under Certifications or Summary.",
            "onsite_location":    "JD requires onsite/in-person work. "
                                  "Make sure your location/willingness-to-relocate is clear.",
        }.get(rule, f"JD requires '{rule}' which your resume doesn't surface.")
        out.append(Suggestion(
            category="knockout",
            severity="critical",
            message=msg,
            detail={"rule": rule, "jd_match": raw_matches},
        ))

    return out
