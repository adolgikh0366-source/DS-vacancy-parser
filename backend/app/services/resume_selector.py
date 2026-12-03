"""Процедура отбора профильного резюме — раздел 5.5 ТЗ.

Три варианта резюме: «Аналитик», «Создатель ИИ-агентов», «Универсал».
score_variant = sum(weight_i * match_i) / sum(weight_i).
Если разница между score_universal и лучшим < 10% — выбираем «Универсал».
Не отправляем резюме, если score < 0.4 (настраивается MIN_MATCH_SCORE).
"""

import re
from dataclasses import dataclass

from app.services import scoring

RESUME_VARIANTS: dict[str, dict[str, float]] = {
    "Аналитик": {
        "sql": 1.0,
        "python": 0.9,
        "pandas": 0.9,
        "bi": 0.8,
        "statistics": 0.8,
        "etl": 0.6,
    },
    "Создатель ИИ-агентов": {
        "llm": 1.0,
        "bots": 0.9,
        "rag": 0.9,
        "langchain": 0.8,
        "fastapi": 0.7,
        "python": 0.8,
    },
    "Универсал": {
        "sql": 0.8,
        "python": 0.9,
        "pandas": 0.7,
        "bi": 0.6,
        "llm": 0.8,
        "bots": 0.7,
        "rag": 0.6,
    },
}

UNIVERSAL_NAME = "Универсал"
UNIVERSAL_GAP = 0.10  # 10%


@dataclass
class ResumeChoice:
    variant: str | None
    scores: dict[str, float]
    best_score: float
    below_threshold: bool


def extract_requirements(description: str) -> dict[str, float]:
    """Извлечение ключевых требований из описания (NLP-анализ, шаг 2 алгоритма ТЗ).

    Совпадение — по началу слова, чтобы "бот" не находился внутри "работы".
    """
    text = (description or "").lower()
    weights: dict[str, float] = {}
    for canonical, terms in scoring.SKILL_SYNONYMS.items():
        hits = sum(
            1
            for t in terms
            if re.search(rf"(?<![а-яёa-z0-9]){re.escape(t)}", text)
        )
        if hits:
            weights[canonical] = min(1.0, 0.5 + 0.1 * hits)
    return weights


def score_variant(variant_name: str, required_skills: dict[str, float]) -> float:
    """Соответствие варианта резюме требованиям: match = 1 есть в резюме,
    0.5 — частично, 0 — нет (раздел 5.5 ТЗ)."""
    variant_skills = set(RESUME_VARIANTS[variant_name])
    if not required_skills:
        return 0.0
    total_weight = sum(required_skills.values())
    weighted = sum(
        weight * scoring.match_degree(skill, variant_skills)
        for skill, weight in required_skills.items()
    )
    return round(weighted / total_weight, 4)


def select_resume(
    description: str,
    required_skills: dict[str, float] | None = None,
    candidate_skills: set[str] | None = None,
    min_match_score: float = 0.4,
) -> ResumeChoice:
    """Шаги 3-6 алгоритма ТЗ. Возвращает variant=None, если соответствие ниже порога."""
    candidate_skills = candidate_skills or set()
    requirements = required_skills if required_skills is not None else extract_requirements(description)

    if not requirements:
        return ResumeChoice(
            variant=None,
            scores={name: 0.0 for name in RESUME_VARIANTS},
            best_score=0.0,
            below_threshold=True,
        )

    scores = {
        name: score_variant(name, requirements) for name in RESUME_VARIANTS
    }
    best_variant = max(scores, key=scores.get)  # type: ignore[arg-type]
    best_score = scores[best_variant]

    if best_variant != UNIVERSAL_NAME and best_score - scores[UNIVERSAL_NAME] < UNIVERSAL_GAP:
        chosen = UNIVERSAL_NAME
    else:
        chosen = best_variant

    if best_score < min_match_score:
        return ResumeChoice(
            variant=None,
            scores=scores,
            best_score=best_score,
            below_threshold=True,
        )
    return ResumeChoice(variant=chosen, scores=scores, best_score=best_score, below_threshold=False)
