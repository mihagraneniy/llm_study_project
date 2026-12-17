"""День 6. Негативные сценарии: сбои модели и API без реального API и без ключа.

Запуск: python -m demos.day06_failures
Код выхода 1, если хоть один сценарий повёл себя не так, как ожидалось (используется в CI).
"""
import json
import sys
from dataclasses import dataclass, field
from typing import Callable

from gigachat.exceptions import ResponseError

from demos._common import header
from llm_pipeline import client
from llm_pipeline.chain import ChainResult, run_chain
from llm_pipeline.fakes import FakeAPI
from llm_pipeline.logging_config import setup_logging
from llm_pipeline.prompts.routing import FAILED_ANSWER, FALLBACK_ANSWERS

TEXT = "Списали деньги дважды за одну подписку. Верните средства немедленно."
API_URL = "https://gigachat.example/api/v1/chat/completions"


def http_error(code: int) -> ResponseError:
    return ResponseError(API_URL, code, b'{"message": "error"}', None)


@dataclass
class Scenario:
    name: str
    fake: Callable[[], FakeAPI]
    expected_status: str
    expected_calls: int
    text: str = TEXT
    expected_answer: str | None = None
    note: str = ""
    result: ChainResult | None = field(default=None, repr=False)


SCENARIOS = [
    Scenario(
        "Модель вернула текст вместо JSON",
        lambda: FakeAPI(script={"MeaningExtraction": ["Конечно! Вот краткий анализ: клиент недоволен."]}),
        "ok", 6, note="repair-промпт «верни JSON»",
    ),
    Scenario(
        "Пропущен ключ key_points",
        lambda: FakeAPI(script={"StructuredFields": [json.dumps({
            "summary": "Двойное списание", "sentiment": "negative", "urgency": "high",
            "required_actions": ["возврат"],
        })]}),
        "ok", 6, note="repair-промпт «добавь поле key_points»",
    ),
    Scenario(
        "Слишком длинный ответ",
        lambda: FakeAPI(script={"GeneratedResponse": [json.dumps(
            {"response": "Мы очень сожалеем о случившемся. " * 30}, ensure_ascii=False
        )]}),
        "ok", 6, note="repair-промпт «сократи response до 400 символов»",
    ),
    Scenario(
        "Пустой ответ модели",
        lambda: FakeAPI(script={"ChainClassification": [""]}),
        "ok", 6, note="repair-промпт «ответ был пустым»",
    ),
    Scenario(
        "API временно недоступно (2 обрыва связи)",
        lambda: FakeAPI(script={"ChainClassification": [
            ConnectionError("connection reset"), ConnectionError("connection reset"),
        ]}),
        "ok", 7, note="retry: 3-я попытка успешна",
    ),
    Scenario(
        "HTTP 503 от сервера",
        lambda: FakeAPI(script={"GeneratedResponse": [http_error(503)]}),
        "ok", 6, note="retry",
    ),
    Scenario(
        "API лежит полностью",
        lambda: FakeAPI(always={"MeaningExtraction": ConnectionError("connection refused")}),
        "failed", 3, expected_answer=FAILED_ANSWER, note="3 попытки, затем ответ-заглушка",
    ),
    Scenario(
        "Неверный ключ (HTTP 401)",
        lambda: FakeAPI(always={"MeaningExtraction": http_error(401)}),
        "failed", 1, expected_answer=FAILED_ANSWER, note="постоянная ошибка — без повторов",
    ),
    Scenario(
        "Шаг fields стабильно ломается",
        lambda: FakeAPI(always={"StructuredFields": "не JSON"}),
        "degraded", 6, note="1 попытка + 1 починка, цепочка идёт дальше без карточки",
    ),
    Scenario(
        "Шаг answer стабильно ломается",
        lambda: FakeAPI(always={"GeneratedResponse": "{}"}),
        "degraded", 5, expected_answer=FALLBACK_ANSWERS["complaint"], note="шаблонный ответ категории",
    ),
    Scenario(
        "Пустой вход",
        lambda: FakeAPI(),
        "failed", 0, text="   ", expected_answer=FAILED_ANSWER, note="отклонён до вызова API",
    ),
]


def run_scenario(scenario: Scenario) -> tuple[bool, FakeAPI]:
    """Прогоняет сценарий и возвращает (совпало ли с ожиданием, фейковый API)."""
    fake = scenario.fake()
    original = client._call_api, client.RETRY_BASE_DELAY
    client._call_api, client.RETRY_BASE_DELAY = fake, 0.0
    try:
        scenario.result = run_chain(scenario.text)
    finally:
        client._call_api, client.RETRY_BASE_DELAY = original
    result = scenario.result
    ok = result.status == scenario.expected_status and len(fake.calls) == scenario.expected_calls
    if scenario.expected_answer is not None:
        ok = ok and result.final_answer == scenario.expected_answer
    return ok, fake


def main() -> None:
    setup_logging()
    passed = 0
    for idx, scenario in enumerate(SCENARIOS, 1):
        header(f"{idx}. {scenario.name}")
        print(f"Ожидаем: {scenario.expected_status}, вызовов API: {scenario.expected_calls} ({scenario.note})")
        ok, fake = run_scenario(scenario)
        result = scenario.result
        print(f"Получили: {result.status}, вызовов API: {len(fake.calls)} -> {' > '.join(fake.calls) or '-'}")
        print(f"Ответ пользователю: {result.final_answer}")
        for item in result.errors:
            print(f"  ошибка: {item[:160]}")
        for item in result.warnings:
            print(f"  предупреждение: {item}")
        print("PASS" if ok else "FAIL")
        passed += ok

    header("Итог")
    print(f"Сценариев отработало как ожидалось: {passed}/{len(SCENARIOS)}")
    sys.exit(0 if passed == len(SCENARIOS) else 1)


if __name__ == "__main__":
    main()
