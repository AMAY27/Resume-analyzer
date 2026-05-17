from analyzer.scorer.education import score_education
from analyzer.scorer.experience import score_experience
from analyzer.scorer.skill_match import score_skill_match
from analyzer.scorer.tfidf import score_tfidf
from analyzer.scorer.title_match import score_title_match


def test_skill_match_all_required_met():
    b = score_skill_match(
        required_skills=["Python", "Go"],
        preferred_skills=["Kafka"],
        resume_skills_all=["Python", "Go", "Kafka", "Docker"],
    )
    assert b.score == 1.0


def test_skill_match_partial():
    b = score_skill_match(
        required_skills=["Python", "Go", "Rust"],
        preferred_skills=["Kafka"],
        resume_skills_all=["Python", "Go", "Kafka"],
    )
    # 2/3 required * 0.7 + 1/1 preferred * 0.3 = 0.467 + 0.3 = 0.767
    assert 0.75 < b.score < 0.78


def test_skill_match_demonstrated_bonus():
    b = score_skill_match(
        required_skills=["Python"],
        preferred_skills=[],
        resume_skills_all=["Python"],
        resume_skills_in_skills_section=["Python"],
        resume_skills_in_bullets=["Python"],
    )
    assert b.demonstrated_bonus_applied is True
    assert b.score == 1.0  # capped


def test_tfidf_identical_high():
    b = score_tfidf("Senior Python engineer building APIs",
                    "Senior Python engineer building APIs")
    assert b.score > 0.99


def test_tfidf_unrelated_low():
    b = score_tfidf("Senior Python engineer building APIs",
                    "Marketing manager with brand strategy expertise")
    # raw cosine is the unstransformed signal — calibrated score may be
    # higher due to the sqrt curve.
    assert b.raw_cosine < 0.2


def test_title_match_exact():
    b = score_title_match("Senior Software Engineer", "Senior Software Engineer")
    assert b.score == 1.0


def test_title_match_seniority_gap():
    b = score_title_match("Junior Software Engineer", "Senior Software Engineer")
    assert 0.4 < b.score < 0.9


def test_title_match_over_qualified_no_penalty():
    b = score_title_match("Staff Software Engineer", "Senior Software Engineer")
    assert b.score >= 0.9


def test_experience_meets_requirement():
    assert score_experience(6.0, 5).score == 1.0


def test_experience_below_requirement():
    b = score_experience(2.0, 5)
    assert b.score == 0.4


def test_experience_no_requirement():
    assert score_experience(0, None).score == 1.0


def test_education_meets_requirement():
    assert score_education(4, 3).score == 1.0  # masters >= bachelors


def test_education_below_requirement():
    assert score_education(2, 3).score < 1.0
