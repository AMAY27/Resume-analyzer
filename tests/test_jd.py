from analyzer.jd_analyzer.jd_parser import parse_jd
from analyzer.jd_analyzer.knockout import check_knockouts, detect_knockouts


JD = """Senior Backend Engineer

Requirements:
- 5+ years of Python experience
- PostgreSQL and Redis
- AWS and Kubernetes
- Bachelor's degree in Computer Science
- Must be authorized to work in the United States

Preferred:
- Apache Spark
- Terraform
"""


def test_target_title_detected():
    jd = parse_jd(JD)
    assert jd.target_title and "Senior Backend Engineer" in jd.target_title


def test_required_vs_preferred_split():
    jd = parse_jd(JD)
    assert "Python" in jd.required_skills
    assert "PostgreSQL" in jd.required_skills
    assert "AWS" in jd.required_skills
    assert "Kubernetes" in jd.required_skills
    assert "Apache Spark" in jd.preferred_skills
    assert "Terraform" in jd.preferred_skills
    # Preferred shouldn't double-count required
    assert "Python" not in jd.preferred_skills


def test_years_detected():
    jd = parse_jd(JD)
    assert jd.years_required == 5


def test_degree_detected():
    jd = parse_jd(JD)
    assert jd.degree_required_level == 3


def test_knockout_work_auth():
    findings = detect_knockouts(JD)
    assert "work_authorization" in findings.detected


def test_knockout_pass_with_evidence():
    findings = check_knockouts(JD, "I am a U.S. citizen authorized to work.")
    assert findings["work_authorization"] is True


def test_knockout_fail_without_evidence():
    findings = check_knockouts(JD, "No authorization mentioned here.")
    assert findings["work_authorization"] is False
