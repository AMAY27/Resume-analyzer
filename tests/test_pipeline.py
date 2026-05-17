"""End-to-end smoke test on the bundled fixtures."""

from pathlib import Path

from analyzer.pipeline import analyze

FIXTURES = Path(__file__).parent / "fixtures"


def test_pipeline_end_to_end_high_score():
    resume = FIXTURES / "sample_resume.txt"
    jd = (FIXTURES / "sample_jd.txt").read_text()
    report = analyze(resume, jd)

    # Resume is a strong match for the JD; expect a strong score. We deliberately
    # don't aim for >85 here — the fixture resume omits a couple of JD-required
    # skills (Rust, S3, EC2) so the missing-skill suggester has something to flag.
    assert report.final_score >= 70

    # Section detection
    assert "experience" in report.sections_detected
    assert "education" in report.sections_detected
    assert "skills" in report.sections_detected

    # Required-skill matching
    sk = report.breakdown["skill"]
    assert "Python" in sk["required_matched"]
    assert "PostgreSQL" in sk["required_matched"]
    assert "Kubernetes" in sk["required_matched"]

    # Years extraction
    ext = report.breakdown["extracted"]
    assert ext["resume_years"] >= 5
    assert ext["jd_years_required"] == 5

    # Title
    assert ext["resume_title"]
    assert ext["jd_target_title"]


def test_pipeline_returns_json_serializable():
    resume = FIXTURES / "sample_resume.txt"
    jd = (FIXTURES / "sample_jd.txt").read_text()
    report = analyze(resume, jd)
    s = report.to_json()
    assert "final_score" in s
    assert "breakdown" in s
