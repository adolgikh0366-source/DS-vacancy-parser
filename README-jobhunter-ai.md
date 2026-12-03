# JobHunter AI — ИИ-агент «Макс» по поиску работы и заказов

Реализация ТЗ версии 2.0: автоматизация поиска вакансий для junior-аналитика
и фриланс-заказов для создателей ИИ-агентов в русскоязычном сегменте.

## Возможности

- **Автосбор вакансий** (раздел 5.1 ТЗ) — каждые 4 часа: HH.ru (официальный API),
  SuperJob (API с ключом). Приоритет — удалёнка и г. Самара, публикации за 7 дней.
- **Автосбор фриланс-заказов** (раздел 5.2) — каждые 2 часа: FL.ru, Freelance.ru,
  Pchel.net (парсинг с уважением robots.txt и задержками), Kwork (API).
- **Балльная оценка вакансий** (раздел 5.6): `score_total = 0.30 × рейтинг работодателя + 0.40 × совпадение навыков + 0.30 × формат работы`, категории 80+/60–79/40–59/0–39.
- **Автовыбор резюме** (раздел 5.5): три варианта — «Аналитик», «Создатель ИИ-агентов»,
  «Универсал»; правило <10% в пользу «Универсала»; блокировка при соответствии < 0.4.
- **Рассылка резюме** (раздел 5.8): ≤ 50 откликов/день, задержка 30–60 с, персонализация письма через LLM.
- **Уведомления** (раздел 5.9): Email → Telegram → Max; новые вакансии/заказы, ответы на отклики, вакансии с баллом 80+, еженедельный отчёт.
- **Аналитика** (раздел 5.7): еженедельный отчёт по понедельникам в 9:00 — сводка, топ-компании, зарплаты, распределения, конверсия откликов, география, рекомендации.
- **RAG** (раздел 7.3): база знаний (резюме, шаблоны писем, FAQ, площадки) →
  чанкинг → embeddings `text-embedding-004` → Qdrant → retrieval top-5.
- **LLM** (раздел 7.4): Gemini 2.0 Flash (основной, Google AI Studio) с fallback
  на DeepSeek и Groq.
- **Google Calendar** (раздел 7.7): создание событий собеседований.
- **Чат с агентом «Макс»**: персонаж и манера общения — раздел 2 ТЗ.

## Архитектура

```
frontend (React + Vite)  →  backend (FastAPI, API Gateway)  →  сервисы:
  Scoring | Resume Selector | LLM | RAG | Notifications | Analytics | Calendar
                                    ↓
                      Data Collection Layer (HH.ru, SuperJob, парсеры)
                                    ↓
                 PostgreSQL (основная БД) · Redis (кэш/очереди) · Qdrant (векторы)
```

Celery worker + beat выполняют периодические задачи (4ч / 2ч / пн 9:00).

## Быстрый старт

```bash
cp .env.example .env      # заполните GEMINI_API_KEY и ключи источников
docker compose up --build
```

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs

## Локальная разработка

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev

# Тесты бизнес-логики (скоринг 5.6, подбор резюме 5.5)
cd backend && python -m pytest tests/ -q
```

## API (раздел 7.1 ТЗ)

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/api/vacancies` | список вакансий (сортировка по баллам) |
| GET | `/api/vacancies/{id}` | детали + рекомендованное резюме |
| POST | `/api/vacancies/{id}/apply` | отправить резюме |
| GET/POST | `/api/freelance[/{id}[/apply]]` | фриланс-заказы |
| GET | `/api/applications` | история откликов |
| GET/POST | `/api/analytics/report[/build]` | отчёты |
| GET/POST | `/api/settings` | настройки |
| POST | `/api/chat` | чат с агентом |
| POST | `/api/agent/start` / `stop`, GET `/api/agent/status` | управление агентом |
| POST | `/api/calendar/sync` / `event` | Google Calendar |

## Структура

```
backend/
  app/
    agent/orchestrator.py    — полный цикл агента
    api/routes.py            — все эндпоинты ТЗ
    collectors/              — HH.ru, SuperJob, парсеры фриланса
    services/                — scoring, resume_selector, llm, rag,
                               notifications, analytics, applications, calendar
    tasks/                   — Celery beat: 4ч вакансии, 2ч фриланс, пн 9:00 отчёт
    models.py                — схема БД (раздел 5.4 ТЗ)
    alembic/                 — миграции
    knowledge_base/          — база знаний для RAG
  tests/                     — тесты скоринга и отбора резюме
frontend/
  src/pages/                 — Главная, Вакансии, Фриланс, Отклики,
                               Аналитика, Чат, Настройки (палитра раздела 3 ТЗ)
```

## Ключевые переменные окружения

См. `.env.example`: `GEMINI_API_KEY` (LLM), `DATABASE_URL`, `REDIS_URL`,
`QDRANT_URL`, `SUPERJOB_API_KEY`, `SMTP_*` / `TELEGRAM_*` / `MAX_API_*`
(уведомления), `GOOGLE_CREDENTIALS_FILE` (календарь), лимиты рассылки.
