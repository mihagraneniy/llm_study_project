"""Fallback-промпт для плохого ответа модели (день 6)."""
import json

import pytest

from llm_pipeline import repair
from llm_pipeline.errors import LLMAPIError, LLMOutputError
from llm_pipeline.schemas import AnalysisResult, GeneratedResponse

VALID = json.dumps({
    "summary": "Python стал быстрее.",
    "category": "tech",
    "sentiment": "positive",
    "key_points": ["a", "b", "c"],
    "final_answer": "Обновляйтесь.",
}, ensure_ascii=False)


def scripted(monkeypatch, *replies):
    """Подменяет chat_json: отдаёт ответы по очереди, запоминает user-промпты."""
    replies, prompts = list(replies), []

    def fake(system_prompt, user_prompt, schema):
        prompts.append(user_prompt)
        reply = replies.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        return reply

    monkeypatch.setattr(repair, "chat_json", fake)
    return prompts


def test_valid_answer_needs_no_repair(monkeypatch):
    prompts = scripted(monkeypatch, VALID)
    assert repair.call_validated("sys", "задание", AnalysisResult).category == "tech"
    assert len(prompts) == 1


def test_text_instead_of_json_is_repaired(monkeypatch):
    prompts = scripted(monkeypatch, "Конечно! Вот анализ.", VALID)
    result = repair.call_validated("sys", "задание", AnalysisResult)
    assert result.sentiment == "positive"
    assert len(prompts) == 2
    assert "задание" in prompts[1]  # исходная задача сохранена
    assert "Конечно! Вот анализ." in prompts[1]  # модель видит свой ответ
    assert "не является валидным JSON" in prompts[1]


def test_too_long_field_asks_to_shorten(monkeypatch):
    long_answer = json.dumps({"response": "слово " * 200}, ensure_ascii=False)
    prompts = scripted(monkeypatch, long_answer, json.dumps({"response": "коротко"}))
    assert repair.call_validated("sys", "задание", GeneratedResponse).response == "коротко"
    assert "сократи" in prompts[1] and "response" in prompts[1] and "400" in prompts[1]


def test_missing_and_wrong_fields_are_listed():
    data = json.loads(VALID)
    del data["key_points"]
    data["category"] = "sport"
    try:
        repair.parse_model(json.dumps(data), AnalysisResult)
    except LLMOutputError as exc:
        problems = "\n".join(repair.describe_problems(exc))
    assert "key_points" in problems and "добавь" in problems
    assert "category" in problems and "tech" in problems


def test_gives_up_after_one_repair(monkeypatch):
    prompts = scripted(monkeypatch, "мусор", "снова мусор", VALID)
    with pytest.raises(LLMOutputError):
        repair.call_validated("sys", "задание", AnalysisResult)
    assert len(prompts) == 2


def test_api_error_is_not_repaired(monkeypatch):
    prompts = scripted(monkeypatch, LLMAPIError("down", attempts=3, transient=True))
    with pytest.raises(LLMAPIError):
        repair.call_validated("sys", "задание", AnalysisResult)
    assert len(prompts) == 1
