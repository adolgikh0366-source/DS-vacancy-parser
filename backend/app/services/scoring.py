"""Балльная оценка вакансий — раздел 5.6 ТЗ.

score_total = 0.30 * score_employer + 0.40 * score_skills + 0.30 * score_location
"""

from dataclasses import dataclass

WEIGHT_EMPLOYER = 0.30
WEIGHT_SKILLS = 0.40
WEIGHT_LOCATION = 0.30

LOCATION_SCORES = {
    "remote": 100,
    "office_samara": 80,
    "hybrid_samara": 60,
    "office_other": 30,
    "hybrid_other": 20,
    "unknown": 40,
}

CATEGORY_THRESHOLDS = ((80, 100), (60, 79), (40, 59), (0, 39))
CATEGORY_LABELS = {
    "excellent": "Отличное соответствие",
    "good": "Хорошее соответствие",
    "medium": "Среднее соответствие",
    "low": "Низкое соответствие",
}
CATEGORY_ACTIONS = {
    "excellent": "Приоритетный отклик",
    "good": "Отклик рекомендуется",
    "medium": "Отклик по желанию",
    "low": "Не рекомендуется",
}

SKILL_SYNONYMS = {
    "sql": {"sql"},
    "python": {"python", "питон"},
    "pandas": {"pandas", "numpy", "паднас"},
    "bi": {"tableau", "power bi", "powerbi", "metabase", "superset", "bi"},
    "statistics": {"статистик", "ab-тест", "a/b", "ab тест"},
    "etl": {"etl", "elt", "дата-пайплайн"},
    "llm": {"llm", "gpt", "gemini", "openai", "anthropic", "claude", "нейросет"},
    "bots": {"бот", "telegram", "discord", "whatsapp", "chat-bot", "чат-бот"},
    "rag": {"rag", "векторн", "embedding", "эмбеддинг", "qdrant", "pgvector"},
    "langchain": {"langchain", "langgraph", "llamaindex"},
    "fastapi": {"fastapi", "flask", "django"},
}


def normalize_work_format(work_format: str | None, location: str | None, city_priority: str = "Самара") -> str:
    wf = (work_format or "").strip().lower()
    loc = (location or "").strip().lower()
    is_priority_city = bool(city_priority) and city_priority.lower() in loc

    if any(k in wf for k in ("удал", "remote", "дистанцион")) or any(k in loc for k in ("удал", "remote")):
        return "remote"
    if any(k in wf for k in ("гибрид", "hybrid", "смешан")):
        return "hybrid_samara" if is_priority_city else "hybrid_other"
    if any(k in wf for k in ("офис", "office", "на месте")) or (wf == "" and loc and "удал" not in loc):
        if is_priority_city:
            return "office_samara"
        if loc:
            return "office_other"
    return "unknown"


def score_location(work_format: str | None, location: str | None, city_priority: str = "Самара") -> int:
    return LOCATION_SCORES[normalize_work_format(work_format, location, city_priority)]


def score_skills(
    required_skills: dict[str, float],
    candidate_skills: set[str],
) -> float:
    """score_skills = sum(w_i * match_i) / sum(w_i) * 100.

    match_i: 1.0 — навык есть, 0.5 — частично, 0 — отсутствует.
    required_skills: {канонический навык: вес}. Пустой словарь даёт 0.
    """
    total_weight = sum(required_skills.values())
    if total_weight <= 0:
        return 0.0

    weighted = 0.0
    for skill, weight in required_skills.items():
        weighted += weight * match_degree(skill, candidate_skills)
    return round(weighted / total_weight * 100, 2)


def _canonical_terms(skill: str) -> set[str]:
    terms = SKILL_SYNONYMS.get(skill.lower(), {skill.lower()})
    result = set(terms)
    result.add(skill.lower())
    return result


def match_degree(skill: str, candidate_skills: set[str]) -> float:
    """1.0 — точное/синонимичное совпадение, 0.5 — частичное (подстрока), 0 — нет."""
    terms = _canonical_terms(skill)
    lowered = {c.lower() for c in candidate_skills}
    if lowered & terms:
        return 1.0
    for term in terms:
        if any(term in c or c in term for c in lowered if c):
            return 0.5
    return 0.0


def score_employer(rating: float | None) -> float:
    """score_employer = (rating / 5) * 100; без рейтинга — нейтральные 50."""
    if rating is None or rating <= 0:
        return 50.0
    return round(min(rating, 5.0) / 5.0 * 100, 2)


@dataclass
class ScoreBreakdown:
    score_total: float
    score_employer: float
    score_skills: float
    score_location: float
    category: str
    category_label: str
    action: str


def categorize(score_total: float) -> str:
    if score_total >= 80:
        return "excellent"
    if score_total >= 60:
        return "good"
    if score_total >= 40:
        return "medium"
    return "low"


def score_vacancy(
    rating: float | None,
    required_skills: dict[str, float],
    candidate_skills: set[str],
    work_format: str | None,
    location: str | None,
    city_priority: str = "Самара",
) -> ScoreBreakdown:
    employer = score_employer(rating)
    skills = score_skills(required_skills, candidate_skills)
    loc = float(score_location(work_format, location, city_priority))
    total = round(WEIGHT_EMPLOYER * employer + WEIGHT_SKILLS * skills + WEIGHT_LOCATION * loc, 2)
    category = categorize(total)
    return ScoreBreakdown(
        score_total=total,
        score_employer=employer,
        score_skills=skills,
        score_location=loc,
        category=category,
        category_label=CATEGORY_LABELS[category],
        action=CATEGORY_ACTIONS[category],
    )
