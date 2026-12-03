"""Оркестратор ИИ-агента «Макс» — основной цикл работы JobHunter AI.

Цикл: сбор данных -> дедупликация -> балльная оценка (5.6) -> подбор резюме (5.5)
-> рассылка с лимитами (5.8) -> уведомления (5.9). Статус агента хранится в Redis.
"""

import logging
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.collectors.base import BaseCollector, RawOrder, RawVacancy
from app.collectors.demo import DemoOrderCollector, DemoVacancyCollector
from app.collectors.hh_ru import HHCollector
from app.collectors.superjob import SuperJobCollector
from app.collectors.freelance import all_order_collectors
from app.config import settings
from app.models import Company, Customer, FreelanceOrder, Vacancy
from app.services import applications as applications_service
from app.services import notifications
from app.services.resume_selector import select_resume
from app.services.scoring import score_vacancy

logger = logging.getLogger(__name__)
AGENT_STATUS_KEY = "agent:status"
STATUS_RUNNING = "running"
STATUS_IDLE = "idle"
STATUS_STOPPED = "stopped"


def set_agent_status(redis_client, status: str, detail: str = "") -> None:
    redis_client.set(AGENT_STATUS_KEY, status)
    redis_client.set(f"{AGENT_STATUS_KEY}:detail", detail)
    redis_client.set(f"{AGENT_STATUS_KEY}:updated_at", datetime.now().isoformat())


def get_agent_status(redis_client) -> dict:
    return {
        "status": (redis_client.get(AGENT_STATUS_KEY) or b"").decode() or STATUS_IDLE,
        "detail": (redis_client.get(f"{AGENT_STATUS_KEY}:detail") or b"").decode(),
        "updated_at": (redis_client.get(f"{AGENT_STATUS_KEY}:updated_at") or b"").decode(),
    }


def _get_or_create_company(db: Session, raw: RawVacancy) -> Company | None:
    if not raw.company_name:
        return None
    company = db.scalar(
        select(Company).where(Company.source == raw.source, Company.name == raw.company_name)
    )
    if company is None:
        company = Company(
            external_id=raw.extra.get("employer_id"),
            source=raw.source,
            name=raw.company_name,
            rating=raw.company_rating,
            url=raw.extra.get("company_url"),
        )
        db.add(company)
        db.flush()
    elif raw.company_rating is not None and company.rating is None:
        company.rating = raw.company_rating
        db.flush()
    return company


def upsert_vacancy(db: Session, raw: RawVacancy) -> Vacancy | None:
    existing = db.scalar(select(Vacancy).where(Vacancy.external_id == raw.external_id))
    if existing is not None:
        return None
    company = _get_or_create_company(db, raw)
    published = None
    if raw.published_at:
        try:
            published = datetime.fromisoformat(raw.published_at.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            published = None
    vacancy = Vacancy(
        external_id=raw.external_id,
        source=raw.source,
        title=raw.title,
        company_id=company.id if company else None,
        description=raw.description,
        salary_from=raw.salary_from,
        salary_to=raw.salary_to,
        currency=raw.currency,
        location=raw.location,
        work_format=raw.work_format,
        experience=raw.experience,
        published_at=published,
        url=raw.url,
        status="new",
    )
    db.add(vacancy)
    db.flush()
    return vacancy


def score_vacancy_record(db: Session, vacancy: Vacancy, candidate_skills: set[str]) -> Vacancy:
    rating = float(vacancy.company.rating) if vacancy.company and vacancy.company.rating else None
    breakdown = score_vacancy(
        rating=rating,
        required_skills={},  # заполняется из описания ниже
        candidate_skills=candidate_skills,
        work_format=vacancy.work_format,
        location=vacancy.location,
        city_priority=settings.city_priority,
    )
    from app.services.resume_selector import extract_requirements

    requirements = extract_requirements(vacancy.description or "")
    if requirements:
        from app.services.scoring import score_skills

        breakdown.score_skills = score_skills(requirements, candidate_skills)
        breakdown.score_total = round(
            0.30 * breakdown.score_employer
            + 0.40 * breakdown.score_skills
            + 0.30 * breakdown.score_location,
            2,
        )
        from app.services.scoring import categorize, CATEGORY_LABELS, CATEGORY_ACTIONS

        breakdown.category = categorize(breakdown.score_total)
        breakdown.category_label = CATEGORY_LABELS[breakdown.category]
        breakdown.action = CATEGORY_ACTIONS[breakdown.category]

    vacancy.score_total = breakdown.score_total
    vacancy.score_employer_rating = breakdown.score_employer
    vacancy.score_skill_match = breakdown.score_skills
    vacancy.score_location = breakdown.score_location
    db.flush()
    return vacancy


def collect_vacancies(db: Session) -> list[Vacancy]:
    """Раздел 5.1: поиск вакансий каждые 4 часа."""
    if settings.prototype_mode:
        collectors: list[BaseCollector] = [DemoVacancyCollector()]
    else:
        collectors = [HHCollector()]
        if settings.superjob_api_key:
            collectors.append(SuperJobCollector())

    new_vacancies: list[Vacancy] = []
    for collector in collectors:
        try:
            raw_items = collector.fetch()
        except Exception as exc:  # noqa: BLE001
            logger.warning("%s: ошибка сбора: %s", collector.source, exc)
            continue
        for raw in raw_items:
            vacancy = upsert_vacancy(db, raw)
            if vacancy:
                score_vacancy_record(db, vacancy, candidate_skills=_candidate_skills())
                new_vacancies.append(vacancy)
    db.commit()
    return new_vacancies


def collect_freelance(db: Session) -> list[FreelanceOrder]:
    """Раздел 5.2: поиск фриланс-заказов каждые 2 часа."""
    collectors: list[BaseCollector] = (
        [DemoOrderCollector()] if settings.prototype_mode else all_order_collectors()
    )
    new_orders: list[FreelanceOrder] = []
    for collector in collectors:
        try:
            raw_orders: list[RawOrder] = collector.fetch_orders()  # type: ignore[assignment]
        except Exception as exc:  # noqa: BLE001
            logger.warning("%s: ошибка сбора заказов: %s", collector.source, exc)
            continue
        for raw in raw_orders:
            if db.scalar(select(FreelanceOrder).where(FreelanceOrder.external_id == raw.external_id)):
                continue
            customer = None
            if raw.customer_name:
                customer = db.scalar(
                    select(Customer).where(
                        Customer.source == raw.source, Customer.name == raw.customer_name
                    )
                )
                if customer is None:
                    customer = Customer(
                        external_id=raw.extra.get("customer_id"),
                        source=raw.source,
                        name=raw.customer_name,
                        rating=raw.customer_rating,
                        url=raw.extra.get("customer_url"),
                    )
                    db.add(customer)
                    db.flush()
            order = FreelanceOrder(
                external_id=raw.external_id,
                source=raw.source,
                title=raw.title,
                customer_id=customer.id if customer else None,
                description=raw.description,
                budget_from=raw.budget_from,
                budget_to=raw.budget_to,
                currency=raw.currency,
                category=raw.category,
                url=raw.url,
                status="new",
            )
            db.add(order)
            db.flush()
            new_orders.append(order)
    db.commit()
    return new_orders


def _candidate_skills() -> set[str]:
    return {
        "sql", "python", "pandas", "numpy", "bi", "tableau", "power bi", "metabase",
        "статистика", "ab-тесты", "etl", "llm", "боты", "telegram", "rag", "langchain",
        "fastapi", "openai", "gemini",
    }


def run_full_cycle(db: Session, redis_client) -> dict:
    """Полный цикл агента: сбор -> скоринг -> уведомление о приоритетных."""
    set_agent_status(redis_client, STATUS_RUNNING, "Сбор вакансий и заказов")
    try:
        new_vacancies = collect_vacancies(db)
        new_orders = collect_freelance(db)

        high_score = [
            v for v in new_vacancies if float(v.score_total or 0) >= notifications.HIGH_SCORE_THRESHOLD
        ]
        if high_score:
            for vacancy in high_score[:3]:
                notifications.notify_high_score_vacancy(
                    {
                        "score": float(vacancy.score_total or 0),
                        "title": vacancy.title,
                        "company": vacancy.company.name if vacancy.company else "—",
                        "url": vacancy.url,
                    }
                )
        if new_vacancies:
            notifications.notify_new_vacancies(
                [
                    {
                        "score": float(v.score_total or 0),
                        "title": v.title,
                        "company": v.company.name if v.company else "—",
                        "url": v.url,
                    }
                    for v in sorted(new_vacancies, key=lambda x: -float(x.score_total or 0))[:10]
                ]
            )
        if new_orders:
            notifications.notify_new_freelance_orders(
                [{"title": o.title, "budget": o.budget_to or o.budget_from, "url": o.url} for o in new_orders[:10]]
            )
        set_agent_status(
            redis_client,
            STATUS_IDLE,
            f"Найдено: {len(new_vacancies)} вакансий, {len(new_orders)} заказов",
        )
        return {"vacancies": len(new_vacancies), "orders": len(new_orders)}
    except Exception as exc:  # noqa: BLE001
        set_agent_status(redis_client, STATUS_IDLE, f"Ошибка цикла: {exc}")
        raise


def apply_to_target(db: Session, *, vacancy_id: int | None = None, order_id: int | None = None) -> dict:
    """Отклик: выбор резюме по 5.5, персонализация письма через LLM, запись в applications."""
    target = (
        db.get(Vacancy, vacancy_id) if vacancy_id else db.get(FreelanceOrder, order_id)
    )
    if target is None:
        raise ValueError("Вакансия/заказ не найден")

    choice = select_resume(
        description=target.description or "",
        candidate_skills=_candidate_skills(),
        min_match_score=settings.min_match_score,
    )
    if choice.variant is None:
        applications_service.record_application(
            db,
            vacancy=None if order_id else target,
            order=target if order_id else None,
            resume_variant="skipped_low_match",
            status="skipped",
            response_text=f"Соответствие {choice.best_score:.0%} ниже порога {settings.min_match_score}",
        )
        return {"applied": False, "reason": "low_match", "scores": choice.scores}

    if applications_service.daily_limit_reached(db):
        return {"applied": False, "reason": "daily_limit"}

    resume = applications_service.pick_resume(db, choice.variant)
    cover_letter = ""
    from app.services.llm import llm_service

    if llm_service.available and resume:
        cover_letter = llm_service.cover_letter(resume.content or "", target.title, target.description or "")

    application = applications_service.record_application(
        db,
        vacancy=None if order_id else target,
        order=target if order_id else None,
        resume_variant=choice.variant,
        status="sent",
    )
    logger.info(
        "Отклик отправлен: %s (резюме «%s», score %.0f)",
        target.title,
        choice.variant,
        choice.best_score * 100,
    )
    return {
        "applied": True,
        "application_id": application.id,
        "resume_variant": choice.variant,
        "cover_letter": cover_letter,
        "scores": choice.scores,
    }
