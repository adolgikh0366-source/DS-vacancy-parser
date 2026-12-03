"""Модуль уведомлений — раздел 5.9 ТЗ.

Каналы по приоритету: 1. Email, 2. Telegram, 3. Max.
Типы: новые вакансии, новые фриланс-заказы, ответы на отклики,
еженедельный отчёт, вакансии с высоким баллом.
"""

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

HIGH_SCORE_THRESHOLD = 80


def _send_email(subject: str, body: str) -> bool:
    if not (settings.smtp_user and settings.smtp_password and settings.notify_email_to):
        logger.info("Email не настроен, пропуск: %s", subject)
        return False
    msg = MIMEMultipart()
    msg["From"] = settings.smtp_user
    msg["To"] = settings.notify_email_to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)
    return True


def _send_telegram(text: str) -> bool:
    if not (settings.telegram_bot_token and settings.telegram_chat_id):
        logger.info("Telegram не настроен, пропуск уведомления")
        return False
    response = httpx.post(
        f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
        json={"chat_id": settings.telegram_chat_id, "text": text[:4000]},
        timeout=15,
    )
    return response.is_success


def _send_max(text: str) -> bool:
    if not settings.max_api_token:
        logger.info("Max не настроен, пропуск уведомления")
        return False
    try:
        response = httpx.post(
            f"{settings.max_api_url}/messages",
            headers={"Authorization": f"Bearer {settings.max_api_token}"},
            json={"text": text[:4000]},
            timeout=15,
        )
        return response.is_success
    except httpx.HTTPError as exc:
        logger.warning("Max API error: %s", exc)
        return False


def notify(subject: str, body: str) -> dict[str, bool]:
    """Отправка по всем настроенным каналам в порядке приоритета."""
    text = f"{subject}\n\n{body}"
    return {
        "email": _send_email(subject, body),
        "telegram": _send_telegram(text),
        "max": _send_max(text),
    }


def notify_new_vacancies(vacancies: list[dict]) -> dict[str, bool]:
    lines = [
        f"{v['score']:.0f} баллов | {v['title']} | {v['company']} | {v['url']}"
        for v in vacancies
    ]
    return notify(
        "JobHunter AI: новые вакансии",
        f"Найдено вакансий: {len(vacancies)}\n\n" + "\n".join(lines),
    )


def notify_high_score_vacancy(vacancy: dict) -> dict[str, bool]:
    return notify(
        "JobHunter AI: вакансия с высоким баллом!",
        f"{vacancy['score']:.0f} баллов — {vacancy['title']}\n"
        f"Компания: {vacancy['company']}\n{vacancy['url']}",
    )


def notify_new_freelance_orders(orders: list[dict]) -> dict[str, bool]:
    lines = [f"{o['title']} | {o['budget']} | {o['url']}" for o in orders]
    return notify(
        "JobHunter AI: новые фриланс-заказы",
        f"Найдено заказов: {len(orders)}\n\n" + "\n".join(lines),
    )


def notify_application_response(application: dict) -> dict[str, bool]:
    return notify(
        "JobHunter AI: ответ на отклик",
        f"Статус: {application['status']}\n{application.get('response_text', '')}",
    )
