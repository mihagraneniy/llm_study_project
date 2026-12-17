"""Разбор и валидация ответа модели по Pydantic-схеме."""
import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from llm_pipeline.errors import LLMOutputError

__all__ = ["LLMOutputError", "parse_model", "strip_fence"]

ModelT = TypeVar("ModelT", bound=BaseModel)


def strip_fence(raw: str) -> str:
    """Убирает markdown-обёртку ```json ... ```, если модель её добавила."""
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def parse_model(raw: str, model_cls: type[ModelT]) -> ModelT:
    """Превращает сырой ответ модели в объект схемы или бросает LLMOutputError."""
    cleaned = strip_fence(raw or "")
    if not cleaned:
        raise LLMOutputError("Модель вернула пустой ответ.", raw=raw or "", reason="empty")
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMOutputError(
            "Модель вернула невалидный JSON.",
            raw=raw,
            reason="json_decode",
            errors=[{"loc": [], "msg": str(exc)}],
        ) from exc
    try:
        return model_cls.model_validate(data)
    except ValidationError as exc:
        raise LLMOutputError(
            "JSON разобран, но не соответствует схеме.",
            raw=raw,
            reason="validation",
            errors=exc.errors(),
        ) from exc
