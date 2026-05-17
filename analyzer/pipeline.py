"""End-to-end analysis pipeline.

  resume.pdf/.docx/.txt  ─┐
                          ├─► parse ─► segment ─► extract ─┐
  JD text ────────────────┘                                ├─► score ─► suggest ─► AnalysisReport
                          └─► parse_jd ──────────────────────┘

The pipeline is intentionally a plain function (not a class) so it's easy
to call from the CLI, the Flask API, or a test. All state is local.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path
from typing import Union

from .extractor.contact import extract_contact
from .extractor.dates import extract_date_ranges, total_years
from .extractor.entities import extract_entities
from .extractor.skills import extract_skills
from .jd_analyzer.jd_parser import parse_jd
from .jd_analyzer.knockout import check_knockouts, detect_knockouts
from .parsers import normalize_text, parse_docx, parse_pdf
from .parsers.types import ParsedDocument
from .scorer.aggregator import score_resume
from .scorer.education import score_education
from .scorer.experience import score_experience
from .scorer.skill_match import score_skill_match
from .scorer.tfidf import score_tfidf
from .scorer.title_match import score_title_match
from .segmenter import segment_sections
from .suggester.formatting import check_formatting
from .suggester.gap_finder import find_gaps
from .suggester.rewrite import bullet_suggestions
from .suggester.types import Suggestion


@dataclass
class AnalysisReport:
    final_score: float
    breakdown: dict
    suggestions: list[Suggestion] = field(default_factory=list)
    parsed_meta: dict = field(default_factory=dict)
    sections_detected: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "final_score": self.final_score,
            "breakdown": self.breakdown,
            "suggestions": [asdict(s) for s in self.suggestions],
            "parsed_meta": self.parsed_meta,
            "sections_detected": self.sections_detected,
        }

    def to_json(self, **kwargs) -> str:
        return json.dumps(self.to_dict(), indent=2, default=_json_default, **kwargs)


def _json_default(obj):
    if is_dataclass(obj):
        return asdict(obj)
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return str(obj)


def _parse_resume(path: Union[str, Path]) -> ParsedDocument:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(path)
    if suffix in {".docx", ".doc"}:
        return parse_docx(path)
    if suffix in {".txt", ".md"}:
        text = path.read_text(encoding="utf-8", errors="ignore")
        return ParsedDocument(text=normalize_text(text), source_format="txt", page_count=1, raw_pages=[text])
    raise ValueError(f"Unsupported file extension: {suffix} (supports .pdf, .docx, .txt, .md)")


def analyze(
    resume_path: Union[str, Path],
    jd_text: str,
    *,
    enforce_knockouts: bool = False,
) -> AnalysisReport:
    # ---- 1. Parse the resume ----
    parsed = _parse_resume(resume_path)

    # ---- 2. Segment into sections ----
    segments = segment_sections(parsed.text)

    # ---- 3. Extract entities ----
    experience_text = segments.get("experience")
    education_text = segments.get("education")
    skills_text = segments.get("skills")

    # Skills come from the WHOLE resume — many real resumes mention skills
    # in bullets, not just under Skills. We track skills-section-vs-bullets
    # for the demonstrated-skill bonus.
    all_skills = extract_skills(parsed.text)
    in_skills_section = extract_skills(skills_text).canonical_skills if skills_text else []
    in_experience = extract_skills(experience_text).canonical_skills if experience_text else []

    contact = extract_contact(parsed.text)
    date_ranges = extract_date_ranges(experience_text or parsed.text)
    yrs = total_years(date_ranges)
    entities = extract_entities(
        experience_text=experience_text or "",
        education_text=education_text or "",
        full_text=parsed.text,
    )

    # ---- 4. Parse the JD ----
    jd = parse_jd(jd_text or "")

    # ---- 5. Compute scores ----
    skill_breakdown = score_skill_match(
        required_skills=jd.required_skills,
        preferred_skills=jd.preferred_skills,
        resume_skills_all=all_skills.canonical_skills,
        resume_skills_in_skills_section=in_skills_section,
        resume_skills_in_bullets=in_experience,
    )
    tfidf_breakdown = score_tfidf(parsed.text, jd_text)
    title_breakdown = score_title_match(entities.most_recent_title, jd.target_title)
    exp_breakdown = score_experience(yrs, jd.years_required)
    edu_breakdown = score_education(entities.degree_level, jd.degree_required_level)

    knockout_findings = detect_knockouts(jd_text)
    knockout_results = check_knockouts(jd_text, parsed.text)

    final = score_resume(
        skill=skill_breakdown,
        tfidf=tfidf_breakdown,
        title=title_breakdown,
        experience=exp_breakdown,
        education=edu_breakdown,
        knockouts=knockout_results,
        enforce_knockouts=enforce_knockouts,
    )

    # ---- 6. Suggestions ----
    suggestions: list[Suggestion] = []
    suggestions.extend(find_gaps(final, knockout_findings))
    suggestions.extend(check_formatting(parsed.layout_flags, segments))
    suggestions.extend(bullet_suggestions(experience_text or ""))

    # ---- 7. Build report ----
    report = AnalysisReport(
        final_score=final.final,
        breakdown={
            "weights": {
                "skill_match": 0.45, "tfidf": 0.20, "title": 0.15,
                "experience": 0.10, "education": 0.10,
            },
            "component_scores": final.component_scores,
            "weighted_contribution": final.weighted,
            "skill": asdict(skill_breakdown),
            "tfidf": asdict(tfidf_breakdown),
            "title": asdict(title_breakdown),
            "experience": asdict(exp_breakdown),
            "education": asdict(edu_breakdown),
            "knockouts": {
                "detected_in_jd": knockout_findings.detected,
                "verified_against_resume": knockout_results,
                "enforced_zero_final": final.knockout_enforced_zero,
            },
            "extracted": {
                "resume_skills": all_skills.canonical_skills,
                "resume_years": yrs,
                "resume_title": entities.most_recent_title,
                "resume_degree_level": entities.degree_level,
                "jd_target_title": jd.target_title,
                "jd_required_skills": jd.required_skills,
                "jd_preferred_skills": jd.preferred_skills,
                "jd_years_required": jd.years_required,
                "jd_degree_required_level": jd.degree_required_level,
                "contact": asdict(contact),
            },
        },
        suggestions=suggestions,
        parsed_meta={
            "source_format": parsed.source_format,
            "page_count": parsed.page_count,
            "layout_flags": asdict(parsed.layout_flags),
        },
        sections_detected=sorted(segments.sections.keys()),
    )
    return report
