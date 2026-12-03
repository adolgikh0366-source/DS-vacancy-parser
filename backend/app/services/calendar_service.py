"""Сервис календаря — раздел 7.7 ТЗ (Google Calendar API)."""

import logging
from datetime import datetime, timedelta

from app.config import settings

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def _service():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    credentials = service_account.Credentials.from_service_account_file(
        settings.google_credentials_file, scopes=SCOPES
    )
    return build("calendar", "v3", credentials=credentials)


def create_event(summary: str, start: datetime, duration_minutes: int = 60) -> dict | None:
    """Создание события (собеседования) в Google Calendar."""
    end = start + timedelta(minutes=duration_minutes)
    try:
        service = _service()
        event = (
            service.events()
            .insert(
                calendarId="primary",
                body={
                    "summary": summary,
                    "start": {"dateTime": start.isoformat(), "timeZone": "Europe/Samara"},
                    "end": {"dateTime": end.isoformat(), "timeZone": "Europe/Samara"},
                },
            )
            .execute()
        )
        return {"event_id": event["id"], "html_link": event.get("htmlLink")}
    except Exception:  # noqa: BLE001
        logger.exception("Не удалось создать событие в Google Calendar")
        return None
