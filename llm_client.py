# llm_client.py
import json
import os
import re
import time
from typing import Any

from dotenv import load_dotenv
from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole
from pydantic import ValidationError

from schemas import ClassificationResult, GeneratedResponse

load_dotenv()


class LLMOutputError(RuntimeError):
    """Модель вернула ответ, не соответствующий ожидаемой схеме."""

    def __init__(self, message: str, *, raw: str, reason: str, errors: list | None = None):
        super().__init__(message)
        self.raw = raw
        self.reason = reason
        self.errors = errors or []


def _make_client() -> GigaChat:
    return GigaChat(
        credentials=os.environ["GIGACHAT_CREDENTIALS"],
        scope=os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS"),
        base_url="https://api.giga.chat/v1",
        model=os.getenv("GIGACHAT_MODEL", "GigaChat-2-Max"),
        verify_ssl_certs=False,
    )


def _strip_fence(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _validate(raw: str, model_cls) -> Any:
    cleaned = _strip_fence(raw)
    try:
        return model_cls.model_validate_json(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMOutputError(
            "Модель вернула невалидный JSON.",
            raw=raw,
            reason="json_decode",
            errors=[{"msg": str(exc), "loc": [], "type": "json_invalid"}],
        ) from exc
    except ValidationError as exc:
        raise LLMOutputError(
            "JSON разобран, но не соответствует схеме.",
            raw=raw,
            reason="validation",
            errors=exc.errors(),
        ) from exc


CLASSIFICATION_SYSTEM_PROMPT = (
    "Ты — классификатор обращений. Определи категорию текста и intent. "
    "Доступные категории: support, feedback, complaint, sales, general_question. "
    "Верни строго JSON по схеме, без пояснений."
)

CLASSIFICATION_USER_TEMPLATE = "Классифицируй обращение:\n\n{text}"


def classify(text: str) -> ClassificationResult:
    """Шаг 1: определение категории и intent через structured output."""
    client = _make_client()
    chat = Chat(
        model=os.getenv("GIGACHAT_MODEL", "GigaChat-2-Max"),
        messages=[
            Messages(role=MessagesRole.SYSTEM, content=CLASSIFICATION_SYSTEM_PROMPT),
            Messages(
                role=MessagesRole.USER,
                content=CLASSIFICATION_USER_TEMPLATE.format(text=text),
            ),
        ],
        response_format={
            "type": "json_schema",
            "schema": ClassificationResult.model_json_schema(),
            "strict": True,
        },
    )
    response = client.chat(chat)
    raw = response.choices[0].message.content
    return _validate(raw, ClassificationResult)


GENERATION_USER_TEMPLATE = (
    "Текст пользователя:\n{text}\n\n"
    "Определённое намерение (intent): {intent}\n"
    "Сгенерируй ответ с учётом категории и намерения."
)


def generate_response(
    text: str,
    category: str,
    intent: str,
    system_prompt: str,
) -> GeneratedResponse:
    """Шаг 2: генерация ответа с промптом, выбранным router'ом по категории."""
    client = _make_client()
    chat = Chat(
        model=os.getenv("GIGACHAT_MODEL", "GigaChat-2-Max"),
        messages=[
            Messages(role=MessagesRole.SYSTEM, content=system_prompt),
            Messages(
                role=MessagesRole.USER,
                content=GENERATION_USER_TEMPLATE.format(text=text, intent=intent),
            ),
        ],
        response_format={
            "type": "json_schema",
            "schema": GeneratedResponse.model_json_schema(),
            "strict": True,
        },
    )
    response = client.chat(chat)
    raw = response.choices[0].message.content
    return _validate(raw, GeneratedResponse)