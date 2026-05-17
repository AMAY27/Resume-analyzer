"""Text normalization shared by all parsers.

Real resumes contain ligatures (ﬁ, ﬂ), smart quotes, BOMs, exotic bullets,
non-breaking spaces, etc. If we don't normalize, the segmenter and skills
matcher silently miss things ("Reﬁned C++" doesn't contain "C++" via naive
matching because of an invisible ligature).
"""

from __future__ import annotations

import re
import unicodedata

# Common ligatures that PDF extractors leave behind. Map to ASCII equivalents.
LIGATURES: dict[str, str] = {
    "ﬀ": "ff",
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
    "ﬅ": "st",
    "ﬆ": "st",
}

# Smart quotes / dashes / spaces → ASCII.
SMART_PUNCT: dict[str, str] = {
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", "−": "-",
    " ": " ", " ": " ", " ": " ", " ": " ",
    "﻿": "",  # BOM
}

# All bullet glyphs we want to treat as "• " for consistent downstream parsing.
BULLETS: set[str] = set("•●◦‣⁃·▪▫∙")

_MULTISPACE = re.compile(r"[ \t]+")
_MULTILINE = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """Normalize a raw extracted string into a clean canonical form.

    Steps:
      1. Unicode NFKC normalization (decomposes/standardizes characters).
      2. Replace ligatures.
      3. Replace smart quotes/dashes/non-breaking-spaces.
      4. Normalize bullet glyphs to "• ".
      5. Collapse runs of spaces/tabs and excessive blank lines.
    """
    if not text:
        return ""

    s = unicodedata.normalize("NFKC", text)

    out = []
    for ch in s:
        if ch in LIGATURES:
            out.append(LIGATURES[ch])
        elif ch in SMART_PUNCT:
            out.append(SMART_PUNCT[ch])
        elif ch in BULLETS:
            out.append("•")
        else:
            out.append(ch)
    s = "".join(out)

    s = _MULTISPACE.sub(" ", s)
    s = _MULTILINE.sub("\n\n", s)
    # Strip per-line trailing whitespace.
    s = "\n".join(line.rstrip() for line in s.splitlines())
    return s.strip()
