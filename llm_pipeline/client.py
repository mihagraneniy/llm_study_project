"""Тонкая обёртка над GigaChat: только вызов API, без бизнес-логики."""
from functools import lru_cache

from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole
from pydantic import BaseModel

from llm_pipeline.config import get_settings


@lru_cache(maxsize=1)
def get_client() -> GigaChat:
    settings = get_settings()
    return GigaChat(
        credentials=settings.credentials,
        scope=settings.scope,
        base_url=settings.base_url,
        model=settings.model,
        verify_ssl_certs=settings.verify_ssl_certs,
    )


def chat_json(system_prompt: str, user_prompt: str, schema: type[BaseModel]) -> str:
    """Отправляет запрос со structured output и возвращает сырой текст ответа."""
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
