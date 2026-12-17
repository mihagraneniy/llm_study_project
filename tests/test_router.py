"""Routing дня 4 с подменой вызова модели."""
import json
from typing import get_args

import pytest

from llm_pipeline import repair, router
from llm_pipeline.prompts.routing import ROUTING_PROMPTS
from llm_pipeline.schemas import ClassificationResult, RequestCategory


def test_every_category_has_prompt():
    assert set(ROUTING_PROMPTS) == set(get_args(RequestCategory))


@pytest.mark.parametrize("category", get_args(RequestCategory))
def test_route_uses_prompt_of_detected_category(monkeypatch, category):
    calls = []

    def fake_chat_json(system_prompt, user_prompt, schema):
        calls.append(system_prompt)
        if schema is ClassificationResult:
            return json.dumps({"category": category, "intent": "test"})
        return json.dumps({"response": f"ответ для {category}"})

    monkeypatch.setattr(repair, "chat_json", fake_chat_json)
    result = router.route("любой текст")

    assert result.category == category
    assert result.response == f"ответ для {category}"
    assert calls[1] == router.select_prompt(category)
    assert calls[1].startswith(ROUTING_PROMPTS[category])
