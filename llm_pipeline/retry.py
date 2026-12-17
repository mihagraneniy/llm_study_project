"""Повтор вызова API при временных ошибках с экспоненциальной паузой."""
import logging
import time
from typing import Callable, TypeVar

from llm_pipeline.errors import LLMAPIError

logger = logging.getLogger(__name__)

T = TypeVar("T")

# Временные ошибки: сервер перегружен или сбоит, через паузу запрос может пройти.
TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}
# Постоянные ошибки (400, 401, 403, 404, 413, 422): повтор даст тот же результат.
# 401 — неверный или просроченный ключ: повторять бессмысленно, нужно чинить конфигурацию.

# Сетевые ошибки httpx (gigachat использует httpx, в новых версиях — форк httpx2).
# Определяем по имени класса, чтобы не зависеть от конкретной библиотеки.
_NETWORK_ERROR_NAMES = {"TransportError", "TimeoutException"}


def status_code_of(exc: BaseException) -> int | None:
    """HTTP-код из исключения gigachat.ResponseError (новые версии — атрибут, старые — args)."""
    code = getattr(exc, "status_code", None)
    if isinstance(code, int):
        return code
    for arg in getattr(exc, "args", ()):
        if isinstance(arg, int) and 100 <= arg < 600:
            return arg
    return None


def is_network_error(exc: BaseException) -> bool:
    if isinstance(exc, (ConnectionError, TimeoutError)):
        return True
    return any(
        cls.__name__ in _NETWORK_ERROR_NAMES and cls.__module__.split(".")[0].startswith("httpx")
        for cls in type(exc).__mro__
    )


def is_api_error(exc: BaseException) -> bool:
    """Ошибка транспорта или ответа API (а не баг в нашем коде)."""
    if is_network_error(exc):
        return True
    return any(cls.__module__.split(".")[0] == "gigachat" for cls in type(exc).__mro__)


def is_transient(exc: BaseException) -> bool:
    if is_network_error(exc):
        return True
    return status_code_of(exc) in TRANSIENT_STATUS_CODES


def with_retry(
    func: Callable[[], T],
    *,
    attempts: int = 3,
    base_delay: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
    operation: str = "вызов API",
) -> T:
    """Вызывает func(); при временной ошибке повторяет с паузой base_delay * 2**n.

    Ошибки, не относящиеся к API (баги в коде), пробрасываются как есть.
    """
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as exc:  # noqa: BLE001 — классифицируем ниже
            if not is_api_error(exc):
                raise
            code = status_code_of(exc)
            reason = f"{type(exc).__name__}" + (f" (HTTP {code})" if code else "")

            if not is_transient(exc):
                logger.error("%s: постоянная ошибка %s, без повтора", operation, reason)
                raise LLMAPIError(
                    f"Ошибка API без повтора: {reason}. Проверьте ключ и параметры запроса.",
                    attempts=attempt, transient=False, status_code=code,
                ) from exc

            if attempt == attempts:
                logger.error("%s: %s, попытки исчерпаны (%d)", operation, reason, attempts)
                raise LLMAPIError(
                    f"API недоступно после {attempts} попыток: {reason}.",
                    attempts=attempt, transient=True, status_code=code,
                ) from exc

            delay = base_delay * 2 ** (attempt - 1)
            logger.warning(
                "%s: %s, попытка %d/%d, повтор через %.1f с",
                operation, reason, attempt, attempts, delay,
            )
            sleep(delay)
    raise AssertionError("unreachable")  # pragma: no cover
