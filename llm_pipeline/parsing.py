"""Разбор и валидация ответа модели по Pydantic-схеме."""
import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

ModelT = TypeVar("ModelT", bound=BaseModel)


class LLMOutputError(RuntimeError):
    """Модель вернула ответ, не соответствующий ожидаемой схеме."""

    def __init__(self, message: str, *, raw: str, reason: str, errors: list | None = None):
        super().__init__(message)
        self.raw = raw
        self.reason = reason  # empty | json_decode | validation
        self.errors = errors or []

    def describe(self) -> str:
        """Человекочитаемое описание ошибки для вывода в консоль."""
        lines = [f"{self} (причина: {self.reason})"]
        for err in self.errors:
            loc = ".".join(str(part) for part in err.get("loc", [])) or "<корень>"
            lines.append(f"  - {loc}: {err.get('msg')}")
        lines.append(f"  Сырой ответ: {self.raw[:200]!r}")
        return "\n".join(lines)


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
