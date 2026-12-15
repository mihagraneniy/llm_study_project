"""Валидация ответов модели без вызова API (день 3)."""
import json

import pytest

from llm_pipeline.parsing import LLMOutputError, parse_model, strip_fence
from llm_pipeline.schemas import AnalysisResult, BasicAnalysis

VALID = {
    "summary": "Python стал быстрее.",
    "category": "tech",
    "sentiment": "positive",
    "key_points": ["Первое", "Второе", "Третье"],
    "final_answer": "Обновляйтесь.",
}


def test_valid_json_is_parsed():
    result = parse_model(json.dumps(VALID, ensure_ascii=False), AnalysisResult)
    assert result.category == "tech"
    assert len(result.key_points) == 3


def test_markdown_fence_is_stripped():
    raw = "```json\n" + json.dumps(VALID) + "\n```"
    assert strip_fence(raw) == json.dumps(VALID)
    assert parse_model(raw, AnalysisResult).sentiment == "positive"


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        ("", "empty"),
        ("   ", "empty"),
        ("Вот ваш анализ: всё хорошо.", "json_decode"),
        ('{"summary": "обрезано"', "json_decode"),
    ],
)
def test_broken_output_raises_readable_error(raw, reason):
    with pytest.raises(LLMOutputError) as exc_info:
        parse_model(raw, AnalysisResult)
    assert exc_info.value.reason == reason
    assert exc_info.value.describe()


@pytest.mark.parametrize(
    ("patch", "bad_field"),
    [
        ({"final_answer": None}, "final_answer"),
        ({"category": "sport"}, "category"),
        ({"key_points": "один пункт"}, "key_points"),
        ({"key_points": ["a", "b"]}, "key_points"),
        ({"key_points": ["a", "b", "  "]}, "key_points"),
        ({"summary": "x" * 201}, "summary"),
    ],
)
def test_schema_violations_are_reported(patch, bad_field):
    data = {**VALID, **patch}
    data = {k: v for k, v in data.items() if v is not None}
    with pytest.raises(LLMOutputError) as exc_info:
        parse_model(json.dumps(data, ensure_ascii=False), AnalysisResult)
    error = exc_info.value
    assert error.reason == "validation"
    assert any(bad_field in map(str, e["loc"]) for e in error.errors)


def test_basic_analysis_requires_exactly_three_points():
    raw = json.dumps({"summary": "s", "key_points": ["a", "b", "c", "d"], "response": "r"})
    with pytest.raises(LLMOutputError):
        parse_model(raw, BasicAnalysis)
