"""Тесты процедуры отбора резюме — раздел 5.5 ТЗ."""

from app.services.resume_selector import (
    RESUME_VARIANTS,
    UNIVERSAL_NAME,
    extract_requirements,
    select_resume,
)


def test_three_variants_exist():
    assert set(RESUME_VARIANTS) == {"Аналитик", "Создатель ИИ-агентов", "Универсал"}


def test_extract_requirements():
    description = (
        "Требуется аналитик данных: SQL, Python (pandas), Power BI, "
        "статистический анализ, A/B-тесты, ETL-процессы."
    )
    requirements = extract_requirements(description)
    assert "sql" in requirements
    assert "python" in requirements
    assert "bi" in requirements
    assert "statistics" in requirements


def test_analyst_resume_for_analytics_vacancy():
    description = "Ищем junior аналитика: SQL, Python, pandas, Power BI, A/B-тесты"
    choice = select_resume(description)
    assert choice.variant == "Аналитик"
    assert choice.best_score >= 0.4


def test_ai_agent_resume_for_llm_vacancy():
    description = (
        "Разработка чат-ботов на Python, интеграция LLM (OpenAI, Gemini), "
        "RAG-системы, векторные базы, LangChain, FastAPI"
    )
    choice = select_resume(description)
    assert choice.variant == "Создатель ИИ-агентов"


def test_universal_fallback_within_10_percent():
    description = "Нужен специалист: SQL, Python, немного LLM, немного BI"
    choice = select_resume(description)
    best = max(choice.scores, key=choice.scores.get)
    gap = abs(choice.scores["Аналитик"] - choice.scores["Создатель ИИ-агентов"])
    if gap < 0.10:
        assert choice.variant == UNIVERSAL_NAME


def test_low_match_skips_application():
    description = "Требуется повар-кондитер с опытом работы в кафе"
    choice = select_resume(description)
    assert choice.variant is None
    assert choice.below_threshold is True


def test_explicit_requirements_override_extraction():
    requirements = {"llm": 1.0, "bots": 1.0, "rag": 1.0, "langchain": 1.0, "fastapi": 1.0}
    choice = select_resume("вакансия", required_skills=requirements)
    assert choice.variant == "Создатель ИИ-агентов"


def test_universal_rule_applies_when_gap_under_10_percent():
    requirements = {"llm": 1.0, "bots": 1.0, "rag": 1.0}
    choice = select_resume("вакансия", required_skills=requirements)
    best = max(choice.scores, key=choice.scores.get)
    if best != UNIVERSAL_NAME and choice.scores[best] - choice.scores[UNIVERSAL_NAME] < 0.10:
        assert choice.variant == UNIVERSAL_NAME
    else:
        assert choice.variant == best
