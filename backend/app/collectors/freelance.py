"""Парсеры фриланс-площадок: FL.ru, Freelance.ru, Pchel.net, Kwork (разделы 5.2, 7.2 ТЗ).

Парсинг через Playwright с уважением robots.txt и задержками между запросами.
Селекторы вынесены в настройки классов — при изменении вёрстки правится один словарь.
"""

import logging
import re

from app.collectors.base import BaseCollector, PoliteHTTPClient, RawOrder
from app.config import settings

logger = logging.getLogger(__name__)


def _parse_budget(text: str | None) -> tuple[int | None, int | None]:
    if not text:
        return None, None
    numbers = [int(n.replace(" ", "").replace("\u00a0", "")) for n in re.findall(r"[\d\s]{4,}", text)]
    if not numbers:
        return None, None
    if "от" in text.lower() or len(numbers) == 1:
        return numbers[0], None
    return numbers[0], numbers[-1]


class PlaywrightOrderCollector(BaseCollector):
    """Базовый парсер фриланс-площадки: requests+bs4 с опциональным JS-рендером Playwright."""

    source = "base"
    listing_url = ""
    item_selector = ""
    selectors: dict[str, str] = {}

    def __init__(self):
        self.http = PoliteHTTPClient(self.listing_url, delay_seconds=3.0)

    def _render_html(self, url: str) -> str | None:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.warning("Playwright не установлен для %s", self.source)
            return None
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(user_agent="JobHunterAI/1.0 (contact@example.com)")
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(1500)
                html = page.content()
                browser.close()
                return html
        except Exception as exc:  # noqa: BLE001
            logger.warning("%s: ошибка рендера %s: %s", self.source, url, exc)
            return None

    def fetch_orders(self, render: bool = False) -> list[RawOrder]:
        if not self.listing_url:
            return []
        path = self.listing_url
        if not self.http.allowed(path):
            logger.warning("%s: robots.txt запрещает обход %s", self.source, path)
            return []
        html: str | None = None
        try:
            html = self.http.get(path).text
        except Exception:  # noqa: BLE001
            html = None
        if render or not html:
            html = self._render_html(self.listing_url) or ""
        if not html:
            return []

        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "html.parser")
        orders: list[RawOrder] = []
        for card in soup.select(self.item_selector)[:50]:
            order = self._parse_card(card)
            if order:
                orders.append(order)
        return orders

    def _parse_card(self, card) -> RawOrder | None:
        def pick(key: str) -> str | None:
            selector = self.selectors.get(key)
            node = card.select_one(selector) if selector else None
            return node.get_text(strip=True) if node else None

        title = pick("title")
        if not title:
            return None
        link_node = card.select_one("a")
        budget_from, budget_to = _parse_budget(pick("budget"))
        return RawOrder(
            external_id=f"{self.source}:{(link_node.get('href') if link_node else title)[:120]}",
            source=self.source,
            title=title,
            description=pick("description") or "",
            customer_name=pick("customer"),
            budget_from=budget_from,
            budget_to=budget_to,
            currency="RUB",
            category=pick("category"),
            url=link_node.get("href") if link_node else self.listing_url,
        )

    def fetch(self):
        return []


class FLCollector(PlaywrightOrderCollector):
    source = "fl"
    listing_url = "https://www.fl.ru/projects/"
    item_selector = ".b-post, .project-preview"
    selectors = {
        "title": ".b-post__title, .pt--t",
        "description": ".b-post__txt, .b-description",
        "budget": ".b-post__price, .b-budget",
        "customer": ".b-post__link, .username",
        "category": ".b-post__link + span",
    }


class FreelanceRuCollector(PlaywrightOrderCollector):
    source = "freelance.ru"
    listing_url = "https://freelance.ru/project/search/?c=18"
    item_selector = ".project-item, .pure-u-1"
    selectors = {
        "title": "a.p-title",
        "description": ".description",
        "budget": ".cost",
        "customer": ".avatar + span",
    }


class PchelCollector(PlaywrightOrderCollector):
    source = "pchel"
    listing_url = "https://pchel.net/jobs/"
    item_selector = ".job-card"
    selectors = {
        "title": ".job-card__title",
        "description": ".job-card__text",
        "budget": ".job-card__price",
        "customer": ".job-card__customer",
    }


class KworkCollector(BaseCollector):
    """Kwork — публичный API/JSON-фид (раздел 5.2 ТЗ)."""

    source = "kwork"

    def fetch_orders(self) -> list[RawOrder]:
        import os

        api_url = settings.kwork_api_url or os.environ.get("KWORK_API_URL", "")
        if not api_url:
            logger.info("Kwork: URL API не настроен (KWORK_API_URL)")
            return []
        import httpx

        try:
            response = httpx.get(api_url, timeout=30)
            response.raise_for_status()
            data = response.json()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Kwork: ошибка запроса: %s", exc)
            return []
        orders: list[RawOrder] = []
        for obj in data.get("response", {}).get("projects", data.get("projects", [])):
            orders.append(
                RawOrder(
                    external_id=f"kwork:{obj.get('id')}",
                    source=self.source,
                    title=obj.get("name", ""),
                    description=obj.get("description", ""),
                    customer_name=obj.get("username"),
                    customer_rating=obj.get("rating"),
                    budget_from=obj.get("price"),
                    budget_to=obj.get("max_price"),
                    currency="RUB",
                    category=obj.get("category_name"),
                    url=f"https://kwork.ru/projects/{obj.get('id')}",
                )
            )
        return orders

    def fetch(self):
        return []


def all_order_collectors() -> list[BaseCollector]:
    return [
        FLCollector(),
        FreelanceRuCollector(),
        PchelCollector(),
        KworkCollector(),
    ]
