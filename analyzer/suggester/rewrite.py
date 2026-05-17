"""Bullet-level rewrite hints.

We don't generate prose here — that needs an LLM and is Phase 4. What we
can do classically: flag bullets that are weak by deterministic heuristics:

  - Doesn't start with a strong action verb.
  - Lacks any quantifiable metric (no numbers, no %).
  - Lists a duty ('responsible for', 'worked on') instead of an outcome.

We surface these as 'rewrite' suggestions with the offending bullet text
in detail.
"""

from __future__ import annotations

import re

from .types import Suggestion

_STRONG_VERBS = {
    "built", "designed", "led", "launched", "shipped", "drove", "owned",
    "architected", "scaled", "reduced", "improved", "increased", "delivered",
    "implemented", "developed", "created", "automated", "migrated", "optimized",
    "mentored", "spearheaded", "negotiated", "deployed", "introduced",
    "established", "transformed", "accelerated", "streamlined", "refactored",
}
_WEAK_PHRASES = [
    "responsible for", "worked on", "helped with", "assisted with",
    "in charge of", "duties included", "tasks included",
]
_BULLET_PREFIX = re.compile(r"^[\s•\-\*•]+")
_HAS_NUMBER = re.compile(r"\d+(?:[.,]\d+)?\s*(?:%|x|\+)?")


def _is_weak(bullet: str) -> tuple[bool, str | None]:
    text = bullet.strip().lower()
    if not text:
        return False, None
    for phrase in _WEAK_PHRASES:
        if phrase in text:
            return True, f"contains weak phrasing '{phrase}'"
    # Strip leading "responsible for" etc handled above. Check first word.
    first_word = re.findall(r"[A-Za-z]+", text)
    if first_word and first_word[0] not in _STRONG_VERBS:
        if not _HAS_NUMBER.search(text):
            return True, "doesn't start with a strong action verb and has no quantified result"
    return False, None


def bullet_suggestions(experience_text: str, max_flags: int = 5) -> list[Suggestion]:
    out: list[Suggestion] = []
    if not experience_text:
        return out
    for raw in experience_text.splitlines():
        line = _BULLET_PREFIX.sub("", raw).strip()
        # Only consider bullet-like lines (start with bullet glyph or "- ").
        if not raw.lstrip().startswith(("•", "-", "*")):
            continue
        if len(line) < 30:
            continue
        weak, why = _is_weak(line)
        if weak:
            out.append(Suggestion(
                category="rewrite",
                severity="info",
                message=f"Bullet flagged: {why}.",
                detail={"bullet": line},
            ))
        if len(out) >= max_flags:
            break
    return out
