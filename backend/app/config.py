from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://jobhunter:jobhunter@localhost:5432/jobhunter"
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "llama-3.3-70b-versatile"

    embedding_provider: str = "gemini"
    embedding_model: str = "text-embedding-004"

    hh_user_agent: str = "JobHunterAI/1.0 (contact@example.com)"
    superjob_api_key: str = ""
    superjob_secret_key: str = ""
    kwork_api_url: str = ""

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    notify_email_to: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    max_api_token: str = ""
    max_api_url: str = "https://botapi.max.ru"

    google_credentials_file: str = "credentials.json"

    max_applications_per_day: int = 50
    application_delay_min_seconds: int = 30
    application_delay_max_seconds: int = 60
    min_match_score: float = 0.4

    city_priority: str = "Самара"

    # Прототипный режим: демо-коллекторы вместо внешних API (оценка без внешних вызовов)
    prototype_mode: bool = False

    search_keywords: list[str] = [
        "junior аналитик",
        "аналитик данных",
        "бизнес-аналитик",
        "создатель ИИ-агентов",
        "разработчик ботов",
    ]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
