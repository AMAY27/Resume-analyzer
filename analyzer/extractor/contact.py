"""Contact-info extraction: email, phone, LinkedIn, GitHub URLs.

Pure regex — no ML needed for this. We're permissive: we'd rather pick up
a slightly malformed phone number than miss one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

_EMAIL = re.compile(r"[\w.+\-]+@[\w\-]+\.[\w.\-]+", re.IGNORECASE)
# International-ish phone: optional +, then 7-15 digits with separators.
_PHONE = re.compile(
    r"(?<!\w)(?:\+?\d{1,3}[\s.\-])?\(?\d{2,4}\)?[\s.\-]?\d{2,4}[\s.\-]?\d{2,4}(?:[\s.\-]?\d{1,4})?(?!\w)"
)
_LINKEDIN = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/(?:in|pub)/[\w\-_/]+",
    re.IGNORECASE,
)
_GITHUB = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+(?:/[\w\-]+)?",
    re.IGNORECASE,
)


@dataclass
class Contact:
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None


def extract_contact(text: str) -> Contact:
    contact = Contact()
    if not text:
        return contact
    if m := _EMAIL.search(text):
        contact.email = m.group(0)
    if m := _PHONE.search(text):
        # Reject if it's clearly a year-range like "2020-2023".
        candidate = m.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        if 7 <= len(digits) <= 15:
            contact.phone = candidate
    if m := _LINKEDIN.search(text):
        contact.linkedin = m.group(0)
    if m := _GITHUB.search(text):
        contact.github = m.group(0)
    return contact
