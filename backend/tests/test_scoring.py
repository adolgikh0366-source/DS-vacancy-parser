"""Тесты балльной оценки вакансий — раздел 5.6 ТЗ."""

from app.services.scoring import (
    categorize,
    normalize_work_format,
    score_location,
    score_skills,
    score_employer,
    score_vacancy,
)


def test_location_scores_match_tz_table():
    assert score_location("remote", None) == 100
    assert score_location("office", "Самара") == 80
    assert score_location("hybrid", "Самара") == 60
    assert score_location("office", "Москва") == 30
    assert score_location("hybrid", "Москва") == 20
    assert score_location(None, None) == 40


def test_normalize_work_format():
    assert normalize_work_format("Удалённая работа", None) == "remote"
    assert normalize_work_format("Гибридный формат", "Самара") == "hybrid_samara"
    assert normalize_work_format("Гибридный формат", "Казань") == "hybrid_other"
    assert normalize_work_format("Полный день, офис", "Самара") == "office_samara"
    assert normalize_work_format(None, None) == "unknown"


def test_score_skills_full_and_partial_match():
    required = {"sql": 1.0, "python": 1.0, "bi": 1.0}
    assert score_skills(required, {"sql", "python", "bi"}) == 100.0
    partial = score_skills(required, {"sql", "pandas"})
    assert 0 < partial < 100
    assert score_skills(required, set()) == 0.0


def test_score_skills_synonyms():
    required = {"llm": 1.0}
    assert score_skills(required, {"gemini"}) == 100.0
    assert score_skills(required, {"нейросети"}) > 0


def test_score_employer():
    assert score_employer(5.0) == 100.0
    assert score_employer(2.5) == 50.0
    assert score_employer(None) == 50.0


def test_score_total_formula():
    result = score_vacancy(
        rating=5.0,
        required_skills={"sql": 1.0},
        candidate_skills={"sql"},
        work_format="remote",
        location=None,
    )
    assert result.score_total == 100.0
    assert result.category == "excellent"
    assert result.action == "Приоритетный отклик"


def test_score_total_weights():
    result = score_vacancy(
        rating=None,
        required_skills={"sql": 1.0},
        candidate_skills=set(),
        work_format=None,
        location=None,
    )
    expected = round(0.30 * 50 + 0.40 * 0 + 0.30 * 40, 2)
    assert result.score_total == expected
    assert result.category == categorize(expected)


def test_categories_thresholds():
    assert categorize(80) == "excellent"
    assert categorize(79.9) == "good"
    assert categorize(60) == "good"
    assert categorize(59.5) == "medium"
    assert categorize(40) == "medium"
    assert categorize(39.9) == "low"
