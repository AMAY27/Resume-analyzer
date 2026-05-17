from analyzer.extractor.skills import extract_skills
from analyzer.extractor.contact import extract_contact
from analyzer.extractor.dates import extract_date_ranges, total_years


def test_skills_basic():
    text = "Built APIs in Python, Go, and PostgreSQL. Used Docker and Kubernetes."
    sk = extract_skills(text).as_set()
    assert "Python" in sk
    assert "Go" in sk
    assert "PostgreSQL" in sk
    assert "Docker" in sk
    assert "Kubernetes" in sk


def test_skills_longest_match_priority():
    text = "Worked with Apache Spark and Spark Streaming."
    sk = extract_skills(text).as_set()
    assert "Apache Spark" in sk


def test_skills_no_false_positive_for_single_letter_in_cpp():
    text = "Wrote C++ for embedded systems."
    sk = extract_skills(text).as_set()
    assert "C++" in sk
    assert "C" not in sk  # the C in C++ shouldn't double-fire


def test_skills_node_vs_nodejs():
    text = "I work with Node.js and React."
    sk = extract_skills(text).as_set()
    assert "Node.js" in sk
    assert "React" in sk


def test_contact():
    text = """Jane Doe
jane.doe@example.com | +1 (415) 555-0142 | linkedin.com/in/janedoe | github.com/janedoe
"""
    c = extract_contact(text)
    assert c.email == "jane.doe@example.com"
    assert c.linkedin and "linkedin.com/in/janedoe" in c.linkedin
    assert c.github and "github.com/janedoe" in c.github
    assert c.phone is not None


def test_date_range_basic():
    text = "Jan 2020 - Dec 2022"
    ranges = extract_date_ranges(text)
    assert len(ranges) == 1
    # Jan 1 2020 to Dec 31 2022 = ~3 years.
    assert abs(ranges[0].years - 3.0) < 0.1


def test_date_range_present():
    text = "March 2018 - Present"
    ranges = extract_date_ranges(text)
    assert len(ranges) == 1
    assert ranges[0].years > 0


def test_total_years_merges_overlap():
    text = "Jan 2020 - Dec 2022\nJune 2021 - June 2023"
    yrs = total_years(extract_date_ranges(text))
    # Merged range is Jan 2020 - June 2023 = ~3.5 years
    assert 3.0 < yrs < 4.0
