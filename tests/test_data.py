"""Проверка, что демо-данные соответствуют заданиям."""
import json
from pathlib import Path
from typing import get_args

from llm_pipeline.parsing import LLMOutputError, parse_model
from llm_pipeline.schemas import AnalysisResult, RequestCategory

DATA = Path(__file__).resolve().parent.parent / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_enough_texts_per_day():
    assert len(load("articles.json")) >= 3  # день 1–2
    assert len(load("news.json")) >= 5  # день 3
    assert len(load("requests.json")) >= 8  # день 4


def test_requests_cover_all_categories():
    categories = {item["expected_category"] for item in load("requests.json")}
    assert categories == set(get_args(RequestCategory))


def test_broken_responses_are_rejected_except_fenced():
    for case in load("broken_responses.json"):
        try:
            parse_model(case["raw"], AnalysisResult)
            accepted = True
        except LLMOutputError:
            accepted = False
        assert accepted == ("markdown" in case["name"]), case["name"]
