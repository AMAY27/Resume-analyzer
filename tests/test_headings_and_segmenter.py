from analyzer.segmenter.headings import canonical_for
from analyzer.segmenter import segment_sections


def test_canonical_lookup():
    assert canonical_for("Work Experience") == "experience"
    assert canonical_for("WORK EXPERIENCE") == "experience"
    assert canonical_for("Professional Experience") == "experience"
    assert canonical_for("Skills:") == "skills"
    assert canonical_for("Technical Skills") == "skills"
    assert canonical_for("Education") == "education"
    assert canonical_for("Hobbies") == "interests"
    assert canonical_for("Made-Up Header") is None


def test_segment_basic():
    text = """Jane Doe
jane@example.com

Summary
Backend engineer.

Experience
Engineer at Acme

Skills
Python, Go
"""
    result = segment_sections(text)
    assert "summary" in result.sections
    assert "experience" in result.sections
    assert "skills" in result.sections
    assert "Backend engineer" in result.sections["summary"]
    assert "Python, Go" in result.sections["skills"]
    assert "Jane Doe" in result.header


def test_inline_heading():
    text = "Skills: Python, Java, SQL"
    result = segment_sections(text)
    assert "Python, Java, SQL" in result.sections.get("skills", "")


def test_unknown_heading_recorded():
    # Only ALL-CAPS unknown headings are flagged (title-case alone is too
    # noisy because it catches Title-Company lines inside Experience).
    text = """MY JOURNEY
Did some stuff.

Skills
Python
"""
    result = segment_sections(text)
    assert "MY JOURNEY" in result.unknown_headings
    assert "skills" in result.sections
