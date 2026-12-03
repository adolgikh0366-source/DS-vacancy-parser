"""Модуль LLM — раздел 7.4 ТЗ.

Основной провайдер: Google AI Studio (Gemini 2.0 Flash).
Резервные: DeepSeek, Groq (OpenAI-совместимые API).
"""

import logging
from abc import ABC, abstractmethod

import httpx
from openai import OpenAI

from app.config import settings

logger = logging.getLogger(__name__)

AGENT_NAME = "Макс"
SYSTEM_PROMPT = (
    f"Ты — {AGENT_NAME}, AI-ассистент по поиску работы и заказов из сервиса JobHunter AI. "
    "Роль: профессиональный, дружелюбный, проактивный помощник. "
    "Манера общения: уверенная, компетентная, без излишней формальности. "
    "Основная задача: находить релевантные вакансии и заказы, помогать с откликами и предоставлять аналитику."
)

COVER_LETTER_PROMPT = (
    "Ты пишешь короткое сопроводительное письмо (3-5 предложений) от имени соискателя. "
    "Используй только факты из резюме, персонализируй письмо под вакансию, "
    "не выдумывай опыт. Язык — русский.\n\n"
    "Резюме:\n{resume}\n\nВакансия: {title}\nОписание: {description}\n"
)


class LLMProvider(ABC):
    name = "base"

    @abstractmethod
    def complete(self, prompt: str, system: str = SYSTEM_PROMPT) -> str: ...


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str):
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(model)

    def complete(self, prompt: str, system: str = SYSTEM_PROMPT) -> str:
        response = self._model.generate_content(
            [{"role": "user", "parts": [prompt]}],
            system_instruction=system,
        )
        return response.text


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, name: str, api_key: str, base_url: str, model: str):
        self.name = name
        self._client = OpenAI(api_key=api_key, base_url=base_url)
        self._model = model

    def complete(self, prompt: str, system: str = SYSTEM_PROMPT) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        )
        return response.choices[0].message.content or ""


class LLMService:
    """Абстракция над провайдерами с автоматическим fallback по цепочке."""

    def __init__(self):
        self._chain: list[LLMProvider] = []
        if settings.gemini_api_key and settings.gemini_api_key != "your_gemini_api_key":
            self._chain.append(
                GeminiProvider(settings.gemini_api_key, settings.gemini_model)
            )
        if settings.deepseek_api_key:
            self._chain.append(
                OpenAICompatibleProvider(
                    "deepseek",
                    settings.deepseek_api_key,
                    settings.deepseek_base_url,
                    settings.deepseek_model,
                )
            )
        if settings.groq_api_key:
            self._chain.append(
                OpenAICompatibleProvider(
                    "groq",
                    settings.groq_api_key,
                    settings.groq_base_url,
                    settings.groq_model,
                )
            )

    @property
    def available(self) -> bool:
        return bool(self._chain)

    def complete(self, prompt: str, system: str = SYSTEM_PROMPT) -> str:
        last_error: Exception | None = None
        for provider in self._chain:
            try:
                return provider.complete(prompt, system)
            except Exception as exc:  # noqa: BLE001 — переходим к следующему провайдеру
                logger.warning("LLM provider %s failed: %s", provider.name, exc)
                last_error = exc
        raise RuntimeError(f"Все LLM-провайдеры недоступны: {last_error}")

    def cover_letter(self, resume: str, title: str, description: str) -> str:
        return self.complete(
            COVER_LETTER_PROMPT.format(resume=resume, title=title, description=description[:4000])
        )

    def chat(self, message: str, history: list[dict] | None = None) -> str:
        context = ""
        for turn in history or []:
            context += f"{'Пользователь' if turn.get('role') == 'user' else AGENT_NAME}: {turn.get('content')}\n"
        prompt = (context + f"Пользователь: {message}").strip()
        return self.complete(prompt)


llm_service = LLMService()
