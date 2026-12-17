"""Retry при временных ошибках API (день 6)."""
import pytest
from gigachat.exceptions import ResponseError

from llm_pipeline.errors import LLMAPIError
from llm_pipeline.retry import is_transient, status_code_of, with_retry


def http_error(code: int) -> ResponseError:
    return ResponseError("https://api.example/chat", code, b"{}", None)


class Flaky:
    """Падает заданными исключениями, потом возвращает 'ok'."""

    def __init__(self, *errors: BaseException):
        self.errors = list(errors)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return "ok"


def no_sleep(log: list):
    return lambda seconds: log.append(seconds)


def test_status_code_is_extracted():
    assert status_code_of(http_error(503)) == 503
    assert status_code_of(ValueError("boom")) is None


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (ConnectionError("reset"), True),
        (TimeoutError("slow"), True),
        (http_error(429), True),
        (http_error(503), True),
        (http_error(401), False),
        (http_error(400), False),
    ],
)
def test_transient_classification(exc, expected):
    assert is_transient(exc) is expected


def test_recovers_after_transient_errors():
    func, sleeps = Flaky(ConnectionError(), http_error(503)), []
    assert with_retry(func, attempts=3, base_delay=1.0, sleep=no_sleep(sleeps)) == "ok"
    assert func.calls == 3
    assert sleeps == [1.0, 2.0]  # экспоненциальная пауза


def test_gives_up_after_all_attempts():
    func, sleeps = Flaky(*(ConnectionError() for _ in range(5))), []
    with pytest.raises(LLMAPIError) as exc_info:
        with_retry(func, attempts=3, sleep=no_sleep(sleeps))
    assert func.calls == 3
    assert exc_info.value.transient and exc_info.value.attempts == 3
    assert len(sleeps) == 2  # после последней попытки не ждём


def test_permanent_error_is_not_retried():
    func, sleeps = Flaky(http_error(401)), []
    with pytest.raises(LLMAPIError) as exc_info:
        with_retry(func, attempts=3, sleep=no_sleep(sleeps))
    assert func.calls == 1 and sleeps == []
    assert exc_info.value.status_code == 401 and not exc_info.value.transient


def test_bug_in_code_is_not_wrapped():
    func = Flaky(ValueError("баг в нашем коде"))
    with pytest.raises(ValueError):
        with_retry(func, attempts=3, sleep=lambda s: None)
    assert func.calls == 1
