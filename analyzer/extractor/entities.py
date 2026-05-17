"""Named-entity extraction (titles, orgs, degree level).

spaCy gives us PERSON/ORG/DATE entities for free. We layer on top:
  - `most_recent_title`: heuristic — first non-empty line of the Experience
    section often contains "Title @ Company" or "Title — Company".
  - `degree_level`: scan the Education section for degree keywords and map
    to a numeric level (used by scorer/education.py).

spaCy is loaded lazily so test/CI runs that don't touch entities don't pay
the 200ms import cost.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional

# Degree keyword -> numeric level. Higher = more advanced.
DEGREE_LEVELS: dict[str, int] = {
    "phd": 5, "ph.d": 5, "doctorate": 5, "doctoral": 5, "dphil": 5,
    "master": 4, "masters": 4, "m.s": 4, "ms ": 4, "msc": 4, "m.sc": 4,
    "m.a": 4, "mba": 4, "m.eng": 4, "meng": 4, "m.tech": 4, "mtech": 4,
    "bachelor": 3, "bachelors": 3, "b.s": 3, "bs ": 3, "bsc": 3, "b.sc": 3,
    "b.a": 3, "ba ": 3, "b.eng": 3, "beng": 3, "b.tech": 3, "btech": 3,
    "associate": 2,
    "diploma": 2,
    "high school": 1, "ged": 1,
}

_TITLE_LINE = re.compile(
    r"^\s*(?P<title>[A-Z][A-Za-z0-9 &/+\-]+?)\s*(?:[@\-—–|,]|at\s)\s*(?P<company>[A-Z].+?)\s*$"
)


@dataclass
class Entities:
    most_recent_title: Optional[str] = None
    titles: list[str] = field(default_factory=list)
    organizations: list[str] = field(default_factory=list)
    degree_level: int = 0
    degree_raw: Optional[str] = None


@lru_cache(maxsize=1)
def _load_nlp():
    """Lazy spaCy loader. Returns None if model isn't installed —
    we fall back to regex-only extraction in that case.
    """
    try:
        import spacy  # type: ignore
        return spacy.load("en_core_web_sm")
    except Exception:
        return None


def _extract_titles_from_experience(experience_text: str) -> list[str]:
    """First-pass: line-by-line regex match on 'Title at Company' patterns."""
    titles: list[str] = []
    for line in experience_text.splitlines():
        line = line.strip()
        if not line or len(line) > 120:
            continue
        m = _TITLE_LINE.match(line)
        if m:
            t = m.group("title").strip()
            # Drop obvious non-titles (dates, single words).
            if len(t.split()) >= 2 or t.lower() in {"engineer", "developer", "manager", "designer", "analyst", "intern"}:
                titles.append(t)
    return titles


def _extract_degree(education_text: str) -> tuple[int, Optional[str]]:
    if not education_text:
        return 0, None
    lower = education_text.lower()
    best_level = 0
    best_raw: Optional[str] = None
    for keyword, level in DEGREE_LEVELS.items():
        if keyword in lower and level > best_level:
            best_level = level
            best_raw = keyword.strip()
    return best_level, best_raw


def extract_entities(
    *,
    experience_text: str = "",
    education_text: str = "",
    full_text: str = "",
) -> Entities:
    """Returns title/org/degree info from the relevant sections."""
    ents = Entities()

    titles = _extract_titles_from_experience(experience_text)
    if titles:
        ents.titles = titles
        ents.most_recent_title = titles[0]

    ents.degree_level, ents.degree_raw = _extract_degree(education_text)

    nlp = _load_nlp()
    if nlp is not None and full_text:
        doc = nlp(full_text[:50_000])  # cap to avoid huge OCR'd docs
        orgs = []
        for ent in doc.ents:
            if ent.label_ == "ORG":
                orgs.append(ent.text)
        # Dedupe preserving order
        seen: set[str] = set()
        ents.organizations = [o for o in orgs if not (o in seen or seen.add(o))]

    return ents
