"""Периодические задачи агента (расписание — в celery_app.py)."""

import logging

from app.db import SessionLocal
from app.tasks.celery_app import celery

logger = logging.getLogger(__name__)


def _redis():
    import redis

    from app.config import settings

    return redis.from_url(settings.redis_url)


@celery.task(name="app.tasks.scheduled.collect_vacancies_task")
def collect_vacancies_task() -> dict:
    from app.agent.orchestrator import collect_vacancies

    db = SessionLocal()
    try:
        vacancies = collect_vacancies(db)
        logger.info("Собрано новых вакансий: %s", len(vacancies))
        return {"vacancies": len(vacancies)}
    finally:
        db.close()


@celery.task(name="app.tasks.scheduled.collect_freelance_task")
def collect_freelance_task() -> dict:
    from app.agent.orchestrator import collect_freelance

    db = SessionLocal()
    try:
        orders = collect_freelance(db)
        logger.info("Собрано новых фриланс-заказов: %s", len(orders))
        return {"orders": len(orders)}
    finally:
        db.close()


@celery.task(name="app.tasks.scheduled.weekly_report_task")
def weekly_report_task() -> dict:
    from datetime import date, timedelta

    from app.services import analytics
    from app.services import notifications

    db = SessionLocal()
    try:
        period_end = date.today()
        period_start = period_end - timedelta(days=7)
        data = analytics.build_report(db, period_start, period_end)
        report = analytics.save_report(db, data, period_start, period_end)

        summary = data["summary"]
        notifications.notify(
            "JobHunter AI: еженедельный отчёт",
            (
                f"Период: {period_start} — {period_end}\n"
                f"Найдено вакансий: {summary['vacancies_found']}\n"
                f"Найдено заказов: {summary['freelance_orders_found']}\n"
                f"Отправлено откликов: {summary['applications_sent']}\n"
                f"Получено ответов: {summary['responses_received']}\n"
                f"Средний балл: {summary['average_score']}\n"
                f"Вакансий с баллом > 80: {summary['vacancies_above_80']}\n\n"
                "Рекомендации:\n- " + "\n- ".join(data["recommendations"])
            ),
        )
        return {"report_id": report.id}
    finally:
        db.close()


@celery.task(name="app.tasks.scheduled.full_cycle_task")
def full_cycle_task() -> dict:
    from app.agent.orchestrator import run_full_cycle

    db = SessionLocal()
    try:
        return run_full_cycle(db, _redis())
    finally:
        db.close()
