"""Анализ текста дней 1–3 с подменённой моделью."""
import json

import pytest

from llm_pipeline import analyzer, repair
from llm_pipeline.prompts.analysis import BEST_PROMPT_KEY, SYSTEM_PROMPTS


def fake_reply(monkeypatch, payload: dict) -> list:
    calls = []

    def fake(system_prompt, user_prompt, schema):
        calls.append((system_prompt, user_prompt, schema))
        return json.dumps(payload, ensure_ascii=False)

    monkeypatch.setattr(repair, "chat_json", fake)
    return calls


def test_analyze_basic_uses_selected_prompt(monkeypatch):
    calls = fake_reply(monkeypatch, {"summary": "s", "key_points": ["a", "b", "c"], "response": "r"})
    result = analyzer.analyze_basic("текст", prompt_key="v2_role")
    assert result.key_points == ["a", "b", "c"]
    assert calls[0][0] == SYSTEM_PROMPTS["v2_role"]
    assert "текст" in calls[0][1]


def test_analyze_basic_defaults_to_best_prompt(monkeypatch):
    calls = fake_reply(monkeypatch, {"summary": "s", "key_points": ["a", "b", "c"], "response": "r"})
    analyzer.analyze_basic("текст")
    assert calls[0][0] == SYSTEM_PROMPTS[BEST_PROMPT_KEY]


def test_unknown_prompt_key_is_rejected():
    with pytest.raises(ValueError):
        analyzer.analyze_basic("текст", prompt_key="v99")


def test_analyze_structured(monkeypatch):
    fake_reply(monkeypatch, {
        "summary": "s", "category": "science", "sentiment": "neutral",
        "key_points": ["a", "b", "c"], "final_answer": "f",
    })
    assert analyzer.analyze_structured("текст").category == "science"
