"""Базовый слой коллекторов — разделы 5.1, 5.2 и 7.2 ТЗ."""

import logging
import time
from dataclasses import dataclass, field
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class RawVacancy:
    external_id: str
    source: str
    title: str
    description: str = ""
    company_name: str | None = None
    company_rating: float | None = None
    salary_from: int | None = None
    salary_to: int | None = None
    currency: str | None = None
    location: str | None = None
    work_format: str | None = None
    experience: str | None = None
    published_at: str | None = None
    url: str | None = None
    extra: dict = field(default_factory=dict)


@dataclass
class RawOrder:
    external_id: str
    source: str
    title: str
    description: str = ""
    customer_name: str | None = None
    customer_rating: float | None = None
    budget_from: int | None = None
    budget_to: int | None = None
    currency: str | None = None
    category: str | None = None
    url: str | None = None
    extra: dict = field(default_factory=dict)


class BaseCollector:
    source = "base"

    def fetch(self) -> list[RawVacancy]:
        raise NotImplementedError

    def fetch_orders(self) -> list[RawOrder]:
        raise NotImplementedError


def _parse_robots(base_url: str) -> RobotFileParser:
    parsed = urlparse(base_url)
    rp = RobotFileParser()
    rp.set_url(f"{parsed.scheme}://{parsed.netloc}/robots.txt")
    try:
        rp.read()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Не удалось прочитать robots.txt для %s: %s", base_url, exc)
    return rp


class PoliteHTTPClient:
    """HTTP-клиент с задержками и уважением robots.txt (раздел 7.2 ТЗ)."""

    def __init__(self, base_url: str, delay_seconds: float = 2.0, respect_robots: bool = True):
        self.base_url = base_url
        self.delay_seconds = delay_seconds
        self._last_request_at = 0.0
        self._robots = _parse_robots(base_url) if respect_robots else None
        self._client = httpx.Client(
            timeout=30,
            headers={"User-Agent": settings.hh_user_agent},
            follow_redirects=True,
        )

    def allowed(self, path: str) -> bool:
        if not self._robots:
            return True
        return self._robots.can_fetch(settings.hh_user_agent, path)

    def get(self, path: str, **kwargs) -> httpx.Response:
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self.delay_seconds:
            time.sleep(self.delay_seconds - elapsed)
        response = self._client.get(path, **kwargs)
        self._last_request_at = time.monotonic()
        response.raise_for_status()
        return response

    def close(self) -> None:
        self._client.close()
