"""Цепочка дня 5 с подменённой моделью: порядок шагов и передача контекста."""
import json

import pytest

from llm_pipeline import chain, repair
from llm_pipeline.prompts.routing import ROUTING_PROMPTS
from llm_pipeline.schemas import (
    ChainClassification,
    GeneratedResponse,
    MeaningExtraction,
    SelfCheckResult,
    StructuredFields,
)

TEXT = "Списали деньги дважды за одну подписку. Верните средства."

MEANING = {
    "main_topic": "двойное списание",
    "user_goal": "вернуть деньги",
    "important_details": ["списание дважды", "одна подписка"],
    "emotion": "раздражение",
}
CLASSIFICATION = {"category": "complaint", "intent": "refund", "reason": "претензия к оплате"}
FIELDS = {
    "summary": "Двойное списание за подписку",
    "sentiment": "negative",
    "urgency": "high",
    "key_points": ["двойное списание", "одна подписка", "требует возврат"],
    "required_actions": ["оформить возврат"],
}


def make_fake(checks: list[bool]):
    """Возвращает подменённый chat_json и список сделанных вызовов."""
    calls = []
    checks = list(checks)

    def fake(system_prompt, user_prompt, schema):
        calls.append({"schema": schema, "system": system_prompt, "user": user_prompt})
        if schema is MeaningExtraction:
            return json.dumps(MEANING, ensure_ascii=False)
        if schema is ChainClassification:
            return json.dumps(CLASSIFICATION, ensure_ascii=False)
        if schema is StructuredFields:
            return json.dumps(FIELDS, ensure_ascii=False)
        if schema is GeneratedResponse:
            n = sum(c["schema"] is GeneratedResponse for c in calls)
            return json.dumps({"response": f"ответ {n}"}, ensure_ascii=False)
        if schema is SelfCheckResult:
            passed = checks.pop(0)
            return json.dumps({
                "contradicts_input": False,
                "contradictions": [],
                "missing_details": [] if passed else ["одна подписка"],
                "passed": passed,
                "comment": "ok" if passed else "не упомянута подписка",
            }, ensure_ascii=False)
        raise AssertionError(schema)

    return fake, calls


def test_steps_run_in_order_and_pass_context(monkeypatch):
    fake, calls = make_fake([True])
    monkeypatch.setattr(repair, "chat_json", fake)

    result = chain.run_chain(TEXT)

    assert [c["schema"] for c in calls] == [
        MeaningExtraction, ChainClassification, StructuredFields, GeneratedResponse, SelfCheckResult,
    ]
    # шаг 2 видит результат шага 1
    assert MEANING["main_topic"] in calls[1]["user"]
    # шаг 3 видит шаги 1 и 2
    assert MEANING["user_goal"] in calls[2]["user"] and CLASSIFICATION["reason"] in calls[2]["user"]
    # шаг 4: промпт выбран по категории, в контексте все предыдущие шаги
    assert calls[3]["system"].startswith(ROUTING_PROMPTS["complaint"])
    assert all(s in calls[3]["user"] for s in ["одна подписка", "претензия к оплате", "оформить возврат"])
    # шаг 5 проверяет именно сгенерированный ответ и знает важные детали
    assert "ответ 1" in calls[4]["user"] and "списание дважды" in calls[4]["user"]

    assert result.status == "ok"
    assert result.final_answer == "ответ 1"
    assert result.revisions == 0
    assert [t.step for t in result.trace] == [
        "1_extract", "2_classify", "3_fields", "4_answer", "5_self_check",
    ]


def test_failed_check_triggers_one_revision(monkeypatch):
    fake, calls = make_fake([False, True])
    monkeypatch.setattr(repair, "chat_json", fake)

    result = chain.run_chain(TEXT)

    assert result.revisions == 1
    assert result.final_answer == "ответ 2"
    assert result.self_check.passed
    revision_call = [c for c in calls if c["schema"] is GeneratedResponse][1]
    assert "ответ 1" in revision_call["user"] and "не упомянута подписка" in revision_call["user"]


@pytest.mark.parametrize("checks", [[False, False]])
def test_revisions_are_limited(monkeypatch, checks):
    fake, calls = make_fake(checks)
    monkeypatch.setattr(repair, "chat_json", fake)

    result = chain.run_chain(TEXT)

    assert result.revisions == chain.MAX_REVISIONS
    assert not result.self_check.passed
    assert sum(c["schema"] is GeneratedResponse for c in calls) == 1 + chain.MAX_REVISIONS
