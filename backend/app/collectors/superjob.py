"""Коллектор SuperJob — официальный API с ключом (раздел 7.2 ТЗ)."""

import logging

import httpx

from app.config import settings
from app.collectors.base import BaseCollector, RawOrder, RawVacancy

logger = logging.getLogger(__name__)

API_BASE = "https://api.superjob.ru/2.0"


def _auth_header() -> dict:
    return {"X-Api-App-Id": settings.superjob_api_key}


class SuperJobCollector(BaseCollector):
    source = "superjob"

    def __init__(self):
        self._client = httpx.Client(
            base_url=API_BASE, timeout=30, headers=_auth_header()
        )

    def search_vacancies(self, keywords: list[str] | None = None) -> list[RawVacancy]:
        if not settings.superjob_api_key:
            logger.info("SuperJob: ключ API не настроен")
            return []
        keywords = keywords or settings.search_keywords
        results: list[RawVacancy] = []
        for keyword in keywords:
            try:
                response = self._client.get(
                    "/vacancies/",
                    params={
                        "keywords[0][skls]": keyword,
                        "catalogues": 33,  # IT, интернет, телеком
                        "count": 50,
                    },
                )
                response.raise_for_status()
                objects = response.json().get("objects", [])
            except httpx.HTTPError as exc:
                logger.warning("SuperJob: ошибка поиска по '%s': %s", keyword, exc)
                continue
            for obj in objects:
                results.append(
                    RawVacancy(
                        external_id=f"superjob:{obj['id']}",
                        source=self.source,
                        title=obj.get("profession", ""),
                        description=obj.get("candidat", ""),
                        company_name=obj.get("firm_name"),
                        company_rating=obj.get("client_rating") if "client_rating" in obj else None,
                        salary_from=obj.get("payment_from") or None,
                        salary_to=obj.get("payment_to") or None,
                        currency=obj.get("currency"),
                        location=obj.get("town", {}).get("title") if isinstance(obj.get("town"), dict) else obj.get("town"),
                        work_format="remote" if obj.get("type_of_work", {}).get("id") in ("10", "11") else "office",
                        experience=obj.get("experience", {}).get("title") if isinstance(obj.get("experience"), dict) else None,
                        published_at=str(obj.get("date_published")),
                        url=obj.get("link"),
                        extra={"keyword": keyword},
                    )
                )
        return results

    def fetch(self) -> list[RawVacancy]:
        return self.search_vacancies()

    def fetch_orders(self) -> list[RawOrder]:
        return []
