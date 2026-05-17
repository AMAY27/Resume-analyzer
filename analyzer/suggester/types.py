"""Shared types for suggestions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Severity = Literal["info", "warning", "critical"]
Category = Literal[
    "missing_required_skill",
    "missing_preferred_skill",
    "demonstrated_skill",
    "title_gap",
    "experience_gap",
    "education_gap",
    "knockout",
    "formatting",
    "section",
    "rewrite",
]


@dataclass
class Suggestion:
    category: Category
    severity: Severity
    message: str
    detail: dict = field(default_factory=dict)
