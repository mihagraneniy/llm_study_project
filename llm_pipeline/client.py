"""Тонкая обёртка над GigaChat: только вызов API и повтор при временных ошибках."""
import os
from functools import lru_cache

from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole
from pydantic import BaseModel

from llm_pipeline.config import get_settings
from llm_pipeline.retry import with_retry

RETRY_ATTEMPTS = int(os.getenv("LLM_RETRY_ATTEMPTS", "3"))
RETRY_BASE_DELAY = float(os.getenv("LLM_RETRY_BASE_DELAY", "1.0"))


@lru_cache(maxsize=1)
def get_client() -> GigaChat:
    settings = get_settings()
    return GigaChat(
        credentials=settings.credentials,
        scope=settings.scope,
        base_url=settings.base_url,
        model=settings.model,
        verify_ssl_certs=settings.verify_ssl_certs,
        timeout=settings.timeout,
    )


def _call_api(system_prompt: str, user_prompt: str, schema: type[BaseModel]) -> str:
    """Один HTTP-запрос к модели со structured output. Возвращает сырой текст ответа."""
    chat = Chat(
        model=get_settings().model,
        messages=[
            Messages(role=MessagesRole.SYSTEM, content=system_prompt),
            Messages(role=MessagesRole.USER, content=user_prompt),
        ],
        response_format={
            "type": "json_schema",
            "schema": schema.model_json_schema(),
            "strict": True,
        },
    )
    response = get_client().chat(chat)
    return response.choices[0].message.content or ""


def chat_json(system_prompt: str, user_prompt: str, schema: type[BaseModel]) -> str:
    """Запрос к модели с повтором при временных ошибках API."""
    return with_retry(
        lambda: _call_api(system_prompt, user_prompt, schema),
        attempts=RETRY_ATTEMPTS,
        base_delay=RETRY_BASE_DELAY,
        operation=f"запрос {schema.__name__}",
    )
