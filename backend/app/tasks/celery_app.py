from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery = Celery(
    "jobhunter",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.scheduled"],
)

celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Europe/Samara",
    beat_schedule={
        # Раздел 5.1 ТЗ: поиск вакансий каждые 4 часа
        "collect-vacancies-every-4h": {
            "task": "app.tasks.scheduled.collect_vacancies_task",
            "schedule": crontab(minute=0, hour="*/4"),
        },
        # Раздел 5.2 ТЗ: поиск фриланс-заказов каждые 2 часа
        "collect-freelance-every-2h": {
            "task": "app.tasks.scheduled.collect_freelance_task",
            "schedule": crontab(minute=30, hour="*/2"),
        },
        # Раздел 5.7 ТЗ: еженедельный отчёт — понедельник, 9:00
        "weekly-report-monday-9am": {
            "task": "app.tasks.scheduled.weekly_report_task",
            "schedule": crontab(minute=0, hour=9, day_of_week=1),
        },
    },
)
