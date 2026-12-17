"""Классификация обращения и routing на промпт по категории: день 4."""
from pydantic import BaseModel

from llm_pipeline.prompts.routing import (
    ANSWER_LIMIT_PROMPT,
    CLASSIFICATION_SYSTEM_PROMPT,
    CLASSIFICATION_USER_TEMPLATE,
    GENERATION_USER_TEMPLATE,
    ROUTING_PROMPTS,
)
from llm_pipeline.repair import call_validated
from llm_pipeline.schemas import ClassificationResult, GeneratedResponse, RequestCategory


class RouteResult(BaseModel):
    category: RequestCategory
    intent: str
    response: str
    system_prompt_used: str


def classify(text: str) -> ClassificationResult:
    """Шаг 1: категория и intent."""
    return call_validated(
        CLASSIFICATION_SYSTEM_PROMPT,
        CLASSIFICATION_USER_TEMPLATE.format(text=text),
        ClassificationResult,
    )


def select_prompt(category: str) -> str:
    """Шаг 2: routing — выбор system prompt по категории."""
    return ROUTING_PROMPTS[category] + ANSWER_LIMIT_PROMPT


def generate_response(text: str, classification: ClassificationResult) -> GeneratedResponse:
    """Шаг 3: генерация ответа промптом, выбранным по категории."""
    return call_validated(
        select_prompt(classification.category),
        GENERATION_USER_TEMPLATE.format(
            text=text, category=classification.category, intent=classification.intent
        ),
        GeneratedResponse,
    )


def route(text: str) -> RouteResult:
    classification = classify(text)
    generated = generate_response(text, classification)
    return RouteResult(
        category=classification.category,
        intent=classification.intent,
        response=generated.response,
        system_prompt_used=select_prompt(classification.category),
    )
