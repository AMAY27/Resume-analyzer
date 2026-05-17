"""Knockout-criteria detection.

Real ATS applies "knockout questions" — binary filters that reject
applicants before scoring. We can't ask the user a question, so we instead
detect criteria in the JD and surface them as WARNINGS in the report:
"This JD requires X; we couldn't verify you meet it. Confirm before
applying or risk auto-rejection."

This is a soft-multiplier in the score: by default we don't zero out, but
we do flag the gap loudly in the suggester output.

Knockouts we detect:
  1. Work authorization (no sponsorship / must be authorized).
  2. Security clearance (Secret / Top Secret / TS/SCI).
  3. Location/onsite requirement (must be in <city>; onsite in <city>).
  4. Years of experience (handled separately by experience scorer).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_WORK_AUTH_PATTERNS = [
    r"must be (?:legally )?authorized to work",
    r"authorization to work in the (?:us|u\.s\.|united states)",
    r"u\.?s\.? (?:citizen|citizenship)",
    r"no (?:visa )?sponsorship",
    r"will not sponsor",
    r"green card holder",
    r"permanent resident",
]
_CLEARANCE_PATTERNS = [
    r"security clearance",
    r"(?:top )?secret clearance",
    r"ts\s*/?\s*sci",
    r"dod clearance",
    r"public trust",
    r"active clearance",
]
_ONSITE_PATTERNS = [
    r"must be located in",
    r"must reside in",
    r"on[- ]?site in",
    r"in[- ]?person in",
    r"hybrid (?:in|out of)",
    r"this is an on[- ]?site role",
    r"willing to relocate",
]

# Each rule has a key (used in the report) and a list of regex patterns.
RULES: dict[str, list[re.Pattern]] = {
    "work_authorization": [re.compile(p, re.IGNORECASE) for p in _WORK_AUTH_PATTERNS],
    "security_clearance": [re.compile(p, re.IGNORECASE) for p in _CLEARANCE_PATTERNS],
    "onsite_location":    [re.compile(p, re.IGNORECASE) for p in _ONSITE_PATTERNS],
}


@dataclass
class KnockoutFindings:
    """Each entry lists the raw matched text from the JD for that rule."""
    detected: dict[str, list[str]] = field(default_factory=dict)

    def is_empty(self) -> bool:
        return not self.detected


def detect_knockouts(jd_text: str) -> KnockoutFindings:
    findings = KnockoutFindings()
    if not jd_text:
        return findings
    for key, patterns in RULES.items():
        hits: list[str] = []
        for p in patterns:
            for m in p.finditer(jd_text):
                hits.append(m.group(0))
        if hits:
            findings.detected[key] = hits
    return findings


def check_knockouts(jd_text: str, resume_text: str) -> dict[str, bool]:
    """Heuristic verification: given knockouts detected in the JD, does the
    resume contain *any* evidence the candidate satisfies it?

    Returns {rule_key: passed_bool}. A rule passes if either:
      - The rule wasn't in the JD (vacuously true), OR
      - The resume contains corroborating language.

    This is intentionally permissive — we'd rather emit a warning than a
    hard reject.
    """
    findings = detect_knockouts(jd_text)
    result: dict[str, bool] = {}
    rtext = (resume_text or "").lower()
    corroborate = {
        "work_authorization": ["authorized to work", "u.s. citizen", "us citizen", "permanent resident", "green card"],
        "security_clearance": ["clearance", "ts/sci", "top secret", "secret clearance", "dod"],
        "onsite_location": [],  # location is rarely stated in resumes; never auto-pass
    }
    for rule in RULES:
        if rule not in findings.detected:
            result[rule] = True
            continue
        evidence = corroborate.get(rule, [])
        result[rule] = any(e in rtext for e in evidence) if evidence else False
    return result
