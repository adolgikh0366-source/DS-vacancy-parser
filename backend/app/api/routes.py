"""API Gateway — эндпоинты из раздела 7.1 ТЗ."""

from datetime import date, datetime, timedelta

import redis
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import AnalyticsReport, Application, FreelanceOrder, Vacancy
from app.services import analytics as analytics_service
from app.services import applications as applications_service
from app.services import notifications
from app.services.llm import llm_service
from app.services.resume_selector import select_resume
from app.services.scoring import CATEGORY_ACTIONS, CATEGORY_LABELS

router = APIRouter(prefix="/api")


def _redis_client():
    return redis.from_url(settings.redis_url)


def _vacancy_dict(v: Vacancy) -> dict:
    score = float(v.score_total or 0)
    category = (
        "excellent" if score >= 80 else "good" if score >= 60 else "medium" if score >= 40 else "low"
    )
    return {
        "id": v.id,
        "external_id": v.external_id,
        "source": v.source,
        "title": v.title,
        "company": v.company.name if v.company else None,
        "salary_from": v.salary_from,
        "salary_to": v.salary_to,
        "currency": v.currency,
        "location": v.location,
        "work_format": v.work_format,
        "experience": v.experience,
        "published_at": v.published_at,
        "url": v.url,
        "status": v.status,
        "score_total": score,
        "score_breakdown": {
            "employer": float(v.score_employer_rating or 0),
            "skills": float(v.score_skill_match or 0),
            "location": float(v.score_location or 0),
        },
        "category": category,
        "category_label": CATEGORY_LABELS[category],
        "action": CATEGORY_ACTIONS[category],
    }


def _order_dict(o: FreelanceOrder) -> dict:
    return {
        "id": o.id,
        "external_id": o.external_id,
        "source": o.source,
        "title": o.title,
        "customer": o.customer.name if o.customer else None,
        "customer_rating": float(o.customer.rating) if o.customer and o.customer.rating else None,
        "budget_from": o.budget_from,
        "budget_to": o.budget_to,
        "currency": o.currency,
        "category": o.category,
        "url": o.url,
        "status": o.status,
        "created_at": o.created_at,
    }


# --- Вакансии ---


@router.get("/vacancies")
def list_vacancies(
    min_score: float | None = Query(None),
    source: str | None = Query(None),
    work_format: str | None = Query(None),
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = select(Vacancy).order_by(desc(Vacancy.score_total))
    if min_score is not None:
        query = query.where(Vacancy.score_total >= min_score)
    if source:
        query = query.where(Vacancy.source == source)
    if work_format:
        query = query.where(Vacancy.work_format == work_format)
    vacancies = db.scalars(query.offset(offset).limit(limit)).all()
    return {"items": [_vacancy_dict(v) for v in vacancies], "total": len(vacancies)}


@router.get("/vacancies/{vacancy_id}")
def get_vacancy(vacancy_id: int, db: Session = Depends(get_db)):
    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(status_code=404, detail="Вакансия не найдена")
    result = _vacancy_dict(vacancy)
    result["description"] = vacancy.description
    choice = select_resume(description=vacancy.description or "")
    result["recommended_resume"] = {
        "variant": choice.variant,
        "best_score": round(choice.best_score, 3),
        "scores": {k: round(v, 3) for k, v in choice.scores.items()},
    }
    return result


@router.post("/vacancies/{vacancy_id}/apply")
def apply_vacancy(vacancy_id: int, db: Session = Depends(get_db)):
    from app.agent.orchestrator import apply_to_target

    result = apply_to_target(db, vacancy_id=vacancy_id)
    return result


# --- Фриланс ---


@router.get("/freelance")
def list_freelance(
    limit: int = 50, offset: int = 0, db: Session = Depends(get_db)
):
    orders = db.scalars(select(FreelanceOrder).order_by(desc(FreelanceOrder.created_at)).offset(offset).limit(limit)).all()
    return {"items": [_order_dict(o) for o in orders], "total": len(orders)}


@router.get("/freelance/{order_id}")
def get_freelance(order_id: int, db: Session = Depends(get_db)):
    order = db.get(FreelanceOrder, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    result = _order_dict(order)
    result["description"] = order.description
    return result


@router.post("/freelance/{order_id}/apply")
def apply_freelance(order_id: int, db: Session = Depends(get_db)):
    from app.agent.orchestrator import apply_to_target

    return apply_to_target(db, order_id=order_id)


# --- Отклики ---


@router.get("/applications")
def list_applications(db: Session = Depends(get_db)):
    applications = db.scalars(select(Application).order_by(desc(Application.sent_at))).all()
    return {
        "items": [
            {
                "id": a.id,
                "vacancy_id": a.vacancy_id,
                "order_id": a.order_id,
                "resume_variant": a.resume_variant,
                "sent_at": a.sent_at,
                "status": a.status,
                "response_at": a.response_at,
                "response_text": a.response_text,
            }
            for a in applications
        ]
    }


# --- Аналитика ---


@router.get("/analytics/report")
def get_report(
    report_id: int | None = None,
    db: Session = Depends(get_db),
):
    if report_id:
        report = db.get(AnalyticsReport, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Отчёт не найден")
        return {"id": report.id, "period_start": report.period_start, "period_end": report.period_end, "data": report.data}
    report = db.scalar(select(AnalyticsReport).order_by(desc(AnalyticsReport.created_at)))
    if report is None:
        return {"data": analytics_service.build_report(db)}
    return {"id": report.id, "period_start": report.period_start, "period_end": report.period_end, "data": report.data}


@router.post("/analytics/report/build")
def build_report(
    period_start: date | None = None,
    period_end: date | None = None,
    db: Session = Depends(get_db),
):
    period_end = period_end or date.today()
    period_start = period_start or period_end.replace(day=1)
    data = analytics_service.build_report(db, period_start, period_end)
    report = analytics_service.save_report(db, data, period_start, period_end)
    return {"id": report.id, "data": data}


# --- Настройки ---


@router.get("/settings")
def get_settings_api():
    return {
        "city_priority": settings.city_priority,
        "search_keywords": settings.search_keywords,
        "max_applications_per_day": settings.max_applications_per_day,
        "min_match_score": settings.min_match_score,
        "notifications": {
            "email": bool(settings.notify_email_to and settings.smtp_user),
            "telegram": bool(settings.telegram_bot_token),
            "max": bool(settings.max_api_token),
        },
        "llm_provider": llm_service._chain[0].name if llm_service.available else None,
    }


@router.post("/settings")
def save_settings(payload: dict, db: Session = Depends(get_db)):
    from app.models import Setting

    for key, value in payload.items():
        row = db.scalar(select(Setting).where(Setting.key == key))
        if row is None:
            db.add(Setting(key=key, value={"value": value}))
        else:
            row.value = {"value": value}
    db.commit()
    return {"status": "ok", "saved": list(payload.keys())}


# --- Чат с ИИ-агентом ---


@router.post("/chat")
def chat(payload: dict):
    message = payload.get("message", "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="Пустое сообщение")
    if not llm_service.available:
        return {
            "reply": "LLM-провайдер не настроен. Заполните GEMINI_API_KEY в .env (раздел 7.4 ТЗ).",
            "history": payload.get("history", []),
        }
    reply = llm_service.chat(message, payload.get("history"))
    return {"reply": reply}


# --- Управление агентом ---


@router.post("/agent/start")
def agent_start():
    from app.agent.orchestrator import STATUS_RUNNING, set_agent_status
    from app.tasks.scheduled import full_cycle_task

    full_cycle_task.delay()
    set_agent_status(_redis_client(), STATUS_RUNNING, "Цикл запущен вручную")
    return {"status": "started"}


@router.post("/agent/stop")
def agent_stop():
    from app.agent.orchestrator import STATUS_STOPPED, set_agent_status

    set_agent_status(_redis_client(), STATUS_STOPPED, "Остановлен пользователем")
    return {"status": "stopped"}


@router.get("/agent/status")
def agent_status():
    from app.agent.orchestrator import STATUS_IDLE, get_agent_status

    try:
        return get_agent_status(_redis_client())
    except redis.RedisError:
        return {"status": STATUS_IDLE, "detail": "Redis недоступен", "updated_at": ""}


# --- Google Calendar ---


@router.post("/calendar/sync")
def calendar_sync(db: Session = Depends(get_db)):
    """Синхронизация: ответ на отклик -> событие-напоминание о собеседовании."""
    from app.models import CalendarEvent

    applications = db.scalars(
        select(Application).where(Application.status == "interview")
    ).all()
    created = 0
    for application in applications:
        if application.response_at is None:
            continue
        event = CalendarEvent(
            application_id=application.id,
            summary=f"Собеседование (отклик #{application.id})",
            start_time=application.response_at + timedelta(days=1),
        )
        db.add(event)
        created += 1
    db.commit()
    return {"synced": created}


@router.post("/calendar/event")
def calendar_event(payload: dict, db: Session = Depends(get_db)):
    from app.services.calendar_service import create_event

    start = datetime.fromisoformat(payload["start_time"])
    result = create_event(payload["summary"], start)
    if result is None:
        raise HTTPException(status_code=502, detail="Не удалось создать событие (проверьте GOOGLE_CREDENTIALS_FILE)")
    return result


# --- Уведомления (тестовая отправка) ---


@router.post("/notifications/test")
def test_notification():
    return {"channels": notifications.notify("JobHunter AI", "Тестовое уведомление")}
