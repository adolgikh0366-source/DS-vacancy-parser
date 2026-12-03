"""Рассылка резюме — раздел 5.8 ТЗ.

Ограничения: не более 50 откликов в день, задержка 30-60 секунд между откликами,
персонализация сообщения для каждого отклика. Резюме не отправляется, если score < 0.4.
"""

import logging
import random
import time
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Application, FreelanceOrder, Resume, Vacancy

logger = logging.getLogger(__name__)


def applications_sent_today(db: Session) -> int:
    day_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    return int(
        db.scalar(
            select(func.count(Application.id)).where(Application.sent_at >= day_start)
        )
        or 0
    )


def daily_limit_reached(db: Session) -> bool:
    return applications_sent_today(db) >= settings.max_applications_per_day


def pick_resume(db: Session, variant: str) -> Resume | None:
    return db.scalar(
        select(Resume).where(Resume.variant_name == variant, Resume.is_active.is_(True))
    )


def polite_delay() -> None:
    delay = random.randint(
        settings.application_delay_min_seconds, settings.application_delay_max_seconds
    )
    logger.info("Задержка между откликами: %s c", delay)
    time.sleep(delay)


def record_application(
    db: Session,
    *,
    vacancy: Vacancy | None = None,
    order: FreelanceOrder | None = None,
    resume_variant: str,
    status: str = "sent",
    response_text: str | None = None,
) -> Application:
    application = Application(
        vacancy_id=vacancy.id if vacancy else None,
        order_id=order.id if order else None,
        resume_variant=resume_variant,
        status=status,
        response_at=datetime.now() if status == "responded" else None,
        response_text=response_text,
    )
    db.add(application)
    if vacancy:
        vacancy.status = "applied"
    if order:
        order.status = "applied"
    db.commit()
    db.refresh(application)
    return application


def next_allowed_send_time(db: Session) -> datetime:
    """Время, когда можно отправить следующий отклик с учётом лимитов."""
    if daily_limit_reached(db):
        day_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        return day_start + timedelta(days=1)
    return datetime.now() + timedelta(seconds=settings.application_delay_min_seconds)
