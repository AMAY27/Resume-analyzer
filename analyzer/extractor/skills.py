"""Skill extraction via the curated gazetteer in data/skills_taxonomy.json.

Algorithm — longest-match-first masking:
  1. Build a flat list of (canonical_name, alias, length).
  2. Sort by length descending so multi-word aliases get matched before
     short ones (avoids "Spark" matching inside "Apache Spark").
  3. For each alias, find all matches with custom word boundaries
     (handles C++, C#, single-letter R/C without false positives).
  4. Mark matched character ranges; skip subsequent matches that overlap.

Returns a `SkillExtraction` with:
  - `canonical_skills`: ordered set of canonical names found
  - `mentions`: {canonical_name: [match_positions]} — useful for the
    suggester's "you list X in Skills but never use it in a bullet" check.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Iterable

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "skills_taxonomy.json"


@dataclass
class SkillExtraction:
    canonical_skills: list[str] = field(default_factory=list)
    mentions: dict[str, list[tuple[int, int]]] = field(default_factory=dict)

    def as_set(self) -> set[str]:
        return set(self.canonical_skills)


@lru_cache(maxsize=1)
def load_skill_taxonomy() -> list[dict]:
    """Returns the raw list of skill entries from the JSON file."""
    raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    return raw["skills"]


def _alias_pattern(alias: str) -> re.Pattern:
    """Compile a regex for one alias with smart boundaries.

    Rules:
      - Boundary on alnum side uses (?<![A-Za-z0-9]) / (?![A-Za-z0-9]).
      - Boundary on non-alnum side (e.g., end of "C++") only needs to
        prevent another alnum continuing the token.
      - Single-character alnum aliases (R, C) additionally exclude '+' and
        '#' on the right so we don't false-match inside C++ or C#.
    """
    start = r"(?<![A-Za-z0-9])" if alias[:1].isalnum() else r""
    if len(alias) == 1 and alias.isalnum():
        end = r"(?![A-Za-z0-9+#])"
    else:
        end = r"(?![A-Za-z0-9])" if alias[-1:].isalnum() else r"(?![A-Za-z0-9])"
    return re.compile(start + re.escape(alias) + end, re.IGNORECASE)


@lru_cache(maxsize=1)
def _compiled_aliases() -> list[tuple[str, str, re.Pattern]]:
    """Returns [(canonical, alias, compiled_pattern)] sorted by alias length DESC."""
    items: list[tuple[str, str, re.Pattern]] = []
    for entry in load_skill_taxonomy():
        canonical = entry["name"]
        for alias in entry["aliases"]:
            items.append((canonical, alias, _alias_pattern(alias)))
    items.sort(key=lambda t: len(t[1]), reverse=True)
    return items


def extract_skills(text: str) -> SkillExtraction:
    """Find all canonical skills mentioned in `text`."""
    result = SkillExtraction()
    if not text:
        return result

    # Track masked ranges so we don't double-count (e.g., "Spark" inside
    # "Apache Spark" or "JS" inside "Node.js").
    masked: list[tuple[int, int]] = []

    def _overlaps(s: int, e: int) -> bool:
        for ms, me in masked:
            if s < me and ms < e:
                return True
        return False

    found_order: list[str] = []
    seen: set[str] = set()

    for canonical, _alias, pattern in _compiled_aliases():
        for m in pattern.finditer(text):
            s, e = m.start(), m.end()
            if _overlaps(s, e):
                continue
            masked.append((s, e))
            result.mentions.setdefault(canonical, []).append((s, e))
            if canonical not in seen:
                seen.add(canonical)
                found_order.append(canonical)

    result.canonical_skills = found_order
    return result


def intersect_skills(a: Iterable[str], b: Iterable[str]) -> set[str]:
    """Convenience: case-insensitive set intersection of canonical names."""
    return set(a) & set(b)
