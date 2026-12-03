"""Демо-коллекторы для прототипного режима (PROTOTYPE_MODE=1).

Используются, когда доступ к внешним API недоступен (HH.ru блокирует
запросы с IP дата-центров). Данные имитируют профиль ТЗ: junior-аналитик
и создатель ИИ-агентов, приоритет — удалёнка и г. Самара.
"""

from app.collectors.base import BaseCollector, RawOrder, RawVacancy


class DemoVacancyCollector(BaseCollector):
    source = "hh"

    VACANCIES = [
        {
            "title": "Junior аналитик данных",
            "description": "Требуется аналитик данных: SQL, Python (pandas, numpy), Power BI, "
                           "статистический анализ, A/B-тесты, ETL-процессы. Удалённая работа.",
            "company": "Технополис", "rating": 4.8, "salary_from": 80000, "salary_to": 120000,
            "location": "Удалённо", "work_format": "remote",
            "url": "https://hh.ru/vacancy/demo-1",
        },
        {
            "title": "Аналитик BI (junior)",
            "description": "Построение дашбордов Metabase и Power BI, SQL, работа с данными, отчётность. Офис в Самаре.",
            "company": "Самара Аналитика", "rating": 4.2, "salary_from": 70000, "salary_to": 95000,
            "location": "Самара", "work_format": "office",
            "url": "https://hh.ru/vacancy/demo-2",
        },
        {
            "title": "Разработчик ИИ-агентов",
            "description": "Разработка чат-ботов на Python, интеграция LLM (OpenAI, Gemini), "
                           "RAG-системы, векторные базы данных, LangChain, FastAPI. Удалённо.",
            "company": "AI Labs", "rating": 4.9, "salary_from": 150000, "salary_to": 220000,
            "location": "Удалённо", "work_format": "remote",
            "url": "https://hh.ru/vacancy/demo-3",
        },
        {
            "title": "Бизнес-аналитик (стажёр)",
            "description": "Сбор требований, описание бизнес-процессов, SQL, Excel, презентации. Гибридный формат, офис в Самаре.",
            "company": "ВолгаСофт", "rating": 3.9, "salary_from": 55000, "salary_to": 80000,
            "location": "Самара", "work_format": "hybrid",
            "url": "https://hh.ru/vacancy/demo-4",
        },
        {
            "title": "Создатель чат-ботов (фриланс + штат)",
            "description": "Разработка Telegram-ботов на Python, интеграция GPT, автоматизация процессов. Офис в Москве.",
            "company": "ЧатМастер", "rating": 3.5, "salary_from": 90000, "salary_to": 140000,
            "location": "Москва", "work_format": "office",
            "url": "https://hh.ru/vacancy/demo-5",
        },
        {
            "title": "Менеджер по продажам ПО",
            "description": "Активные продажи корпоративного ПО, холодные звонки, ведение клиентов. Опыт продаж обязателен.",
            "company": "СейлзПро", "rating": 4.0, "salary_from": 60000, "salary_to": 150000,
            "location": "Самара", "work_format": "office",
            "url": "https://hh.ru/vacancy/demo-6",
        },
        {
            "title": "Аналитик данных (junior, удалённо)",
            "description": "SQL, Python, pandas, визуализация в Tableau, статистика, A/B-тесты. Полностью удалённая работа.",
            "company": "ДатаВью", "rating": 4.6, "salary_from": 85000, "salary_to": 130000,
            "location": "Удалённо", "work_format": "remote",
            "url": "https://hh.ru/vacancy/demo-7",
        },
        {
            "title": "ML-инженер / разработчик ботов",
            "description": "Python, LLM, RAG, LangGraph, FastAPI, чат-боты для поддержки. Гибрид, офис в Самаре.",
            "company": "Иннополис Диджитал", "rating": 4.4, "salary_from": 120000, "salary_to": 180000,
            "location": "Самара", "work_format": "hybrid",
            "url": "https://hh.ru/vacancy/demo-8",
        },
        {
            "title": "Аналитик отчетности",
            "description": "Excel, SQL, построение отчетов. Формат работы не указан.",
            "company": "РегионБанк", "rating": 4.1, "salary_from": 65000, "salary_to": 90000,
            "location": "Самара", "work_format": "unknown",
            "url": "https://hh.ru/vacancy/demo-9",
        },
        {
            "title": "Data Engineer (junior)",
            "description": "Python, SQL, Airflow, ETL-пайплайны, PostgreSQL. Удалённая работа.",
            "company": "КлаудСтек", "rating": 4.7, "salary_from": 100000, "salary_to": 150000,
            "location": "Удалённо", "work_format": "remote",
            "url": "https://hh.ru/vacancy/demo-10",
        },
    ]

    def fetch(self):
        return [
            RawVacancy(
                external_id=f"hh:demo-{i + 1}",
                source=self.source,
                title=v["title"],
                description=v["description"],
                company_name=v["company"],
                company_rating=v["rating"],
                salary_from=v["salary_from"],
                salary_to=v["salary_to"],
                currency="RUR",
                location=v["location"],
                work_format=v["work_format"],
                experience="от 1 года до 3 лет" if i % 2 else "нет опыта",
                url=v["url"],
            )
            for i, v in enumerate(self.VACANCIES)
        ]


class DemoOrderCollector(BaseCollector):
    source = "demo-freelance"

    ORDERS = [
        {
            "title": "Дашборд в Power BI для отдела продаж",
            "description": "Нужен аналитик: подключить PostgreSQL, построить 5 дашбордов Power BI.",
            "customer": "ТорговыйДом+", "rating": 4.7, "budget_from": 30000, "budget_to": 60000,
            "category": "Аналитика",
        },
        {
            "title": "Telegram-бот с GPT для поддержки клиентов",
            "description": "Разработать бота на Python: интеграция OpenAI, база FAQ, RAG.",
            "customer": "ОнлайнШоп", "rating": 4.5, "budget_from": 40000, "budget_to": 80000,
            "category": "Чат-боты",
        },
        {
            "title": "A/B-тест воронки сайта",
            "description": "Спроектировать и проанализировать A/B-тест, SQL, статистика.",
            "customer": "Финтех-стартап", "rating": 4.9, "budget_from": 25000, "budget_to": 50000,
            "category": "Аналитика",
        },
        {
            "title": "Копирайтинг для лендинга",
            "description": "Тексты для лендинга онлайн-курса, 5 страниц.",
            "customer": "КурсПро", "rating": 4.2, "budget_from": 8000, "budget_to": 15000,
            "category": "Тексты",
        },
    ]

    def fetch_orders(self):
        return [
            RawOrder(
                external_id=f"demo-order-{i + 1}",
                source=self.source,
                title=o["title"],
                description=o["description"],
                customer_name=o["customer"],
                customer_rating=o["rating"],
                budget_from=o["budget_from"],
                budget_to=o["budget_to"],
                currency="RUB",
                category=o["category"],
                url="https://demo.local/order/" + str(i + 1),
            )
            for i, o in enumerate(self.ORDERS)
        ]

    def fetch(self):
        return []
