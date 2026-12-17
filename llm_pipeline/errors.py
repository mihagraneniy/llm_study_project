"""Исключения пайплайна. Всё, что может пойти не так из-за модели или API, — наследник LLMError."""


class LLMError(RuntimeError):
    """Базовая ошибка пайплайна: её ловят демо и цепочка."""

    def describe(self) -> str:
        return str(self)


class LLMOutputError(LLMError):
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


class LLMAPIError(LLMError):
    """Вызов API не удался: постоянная ошибка или исчерпаны повторы временной."""

    def __init__(self, message: str, *, attempts: int, transient: bool, status_code: int | None = None):
        super().__init__(message)
        self.attempts = attempts
        self.transient = transient
        self.status_code = status_code


class InputTextError(LLMError):
    """Входной текст не подходит для обработки (например, пустой)."""
