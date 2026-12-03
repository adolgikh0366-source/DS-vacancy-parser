"""Коллектор HH.ru — официальный API (раздел 7.2 ТЗ).

OAuth 2.0 авторизация; поиск GET /vacancies; детали GET /vacancies/{id};
отклик POST /negotiations. User-Agent обязателен.
"""

import logging
from datetime import datetime, timedelta

import httpx

from app.config import settings
from app.collectors.base import BaseCollector, RawVacancy

logger = logging.getLogger(__name__)

API_BASE = "https://api.hh.ru"


class HHCollector(BaseCollector):
    source = "hh"

    def __init__(self):
        self._client = httpx.Client(
            base_url=API_BASE,
            timeout=30,
            headers={"User-Agent": settings.hh_user_agent},
        )

    def _format_param(self, work_format: str | None) -> str | None:
        if not work_format or work_format == "any":
            return None
        return {"remote": "REMOTE", "hybrid": "HYBRID", "office": "ON_SITE"}.get(work_format)

    def search_vacancies(
        self,
        keywords: list[str] | None = None,
        work_format: str | None = None,
        days: int = 7,
        per_page: int = 50,
    ) -> list[RawVacancy]:
        keywords = keywords or settings.search_keywords
        date_from = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        params: dict = {
            "area": 113,  # Россия
            "per_page": per_page,
            "date_from": date_from,
            "experience": "noExperience",  # 0-3 года: junior
            "order_by": "publication_time",
        }
        fmt = self._format_param(work_format)
        if fmt:
            params["work_format"] = fmt
        if work_format in (None, "any"):
            params["search_field"] = "name"

        results: list[RawVacancy] = []
        for keyword in keywords:
            params["text"] = keyword
            try:
                response = self._client.get("/vacancies", params=params)
                response.raise_for_status()
                items = response.json().get("items", [])
            except httpx.HTTPError as exc:
                logger.warning("HH.ru: ошибка поиска по '%s': %s", keyword, exc)
                continue
            for item in items:
                results.append(self._to_raw(item, keyword))
        return results

    def _to_raw(self, item: dict, keyword: str) -> RawVacancy:
        salary = item.get("salary") or {}
        address = item.get("address") or {}
        area = (item.get("area") or {}).get("name")
        schedule = (item.get("work_schedule") or {}).get("id")
        location = address.get("city") or area
        work_format = "remote" if schedule == "remote" else ("hybrid" if schedule == "flexible" else "office")
        snippet = item.get("snippet") or {}
        return RawVacancy(
            external_id=f"hh:{item['id']}",
            source=self.source,
            title=item.get("name", ""),
            description=f"{snippet.get('requirement') or ''}\n{snippet.get('responsibility') or ''}".strip(),
            company_name=(item.get("employer") or {}).get("name"),
            salary_from=salary.get("from"),
            salary_to=salary.get("to"),
            currency=salary.get("currency"),
            location=location,
            work_format=work_format,
            experience=(item.get("experience") or {}).get("name"),
            published_at=item.get("published_at"),
            url=item.get("alternate_url"),
            extra={"keyword": keyword, "employer_id": (item.get("employer") or {}).get("id")},
        )

    def fetch_details(self, vacancy_id: str) -> dict:
        response = self._client.get(f"/vacancies/{vacancy_id}")
        response.raise_for_status()
        return response.json()

    def apply(self, access_token: str, vacancy_id: str, resume_id: str, message: str) -> dict:
        """Отклик POST /negotiations (требуется OAuth-токен соискателя)."""
        response = self._client.post(
            "/negotiations",
            headers={"Authorization": f"Bearer {access_token}"},
            data={"vacancy_id": vacancy_id, "resume_id": resume_id, "message": message},
        )
        response.raise_for_status()
        return response.json() if response.text else {}

    def fetch(self) -> list[RawVacancy]:
        return self.search_vacancies()
