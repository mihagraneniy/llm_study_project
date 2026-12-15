"""Pydantic-схемы ответов модели. Они же задают JSON Schema для structured output."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

SUMMARY_MAX_LEN = 200
ANSWER_MAX_LEN = 150


def _exactly_three(value: list[str]) -> list[str]:
    cleaned = [point.strip() for point in value if point and point.strip()]
    if len(cleaned) != 3:
        raise ValueError("key_points должен содержать ровно 3 непустые строки")
    return cleaned


# --- Дни 1–2: базовый анализ текста -------------------------------------------

class BasicAnalysis(BaseModel):
    summary: str = Field(max_length=SUMMARY_MAX_LEN, description="Краткое резюме текста")
    key_points: list[str] = Field(
        min_length=3, max_length=3, description="Ровно три ключевые мысли"
    )
    response: str = Field(max_length=ANSWER_MAX_LEN, description="Короткий полезный ответ")

    @field_validator("key_points")
    @classmethod
    def check_key_points(cls, value: list[str]) -> list[str]:
        return _exactly_three(value)


# --- День 3: structured output -------------------------------------------------

TopicCategory = Literal["tech", "business", "science", "other"]
Sentiment = Literal["positive", "neutral", "negative"]


class AnalysisResult(BaseModel):
    summary: str = Field(
        max_length=SUMMARY_MAX_LEN, description="Краткое резюме, не более 200 символов"
    )
    category: TopicCategory = Field(description="Тема текста: tech, business, science или other")
    sentiment: Sentiment = Field(description="Тональность: positive, neutral или negative")
    key_points: list[str] = Field(
        min_length=3, max_length=3, description="Ровно три ключевые мысли"
    )
    final_answer: str = Field(
        max_length=ANSWER_MAX_LEN, description="Короткий итоговый ответ, не более 150 символов"
    )

    @field_validator("key_points")
    @classmethod
    def check_key_points(cls, value: list[str]) -> list[str]:
        return _exactly_three(value)


# --- День 4: классификация и routing ------------------------------------------

RequestCategory = Literal["support", "feedback", "complaint", "sales", "general_question"]


class ClassificationResult(BaseModel):
    category: RequestCategory = Field(description="Категория обращения")
    intent: str = Field(max_length=120, description="Краткое описание намерения пользователя")


class GeneratedResponse(BaseModel):
    response: str = Field(max_length=400, description="Ответ пользователю с учётом категории")


# --- День 5: multi-step chain --------------------------------------------------

Urgency = Literal["low", "medium", "high"]


class MeaningExtraction(BaseModel):
    """Шаг 1: смысл текста и детали, которые нельзя потерять."""

    main_topic: str = Field(max_length=150, description="О чём текст, одной фразой")
    user_goal: str = Field(max_length=150, description="Чего хочет автор текста")
    important_details: list[str] = Field(
        max_length=6,
        description="Конкретные факты из текста: числа, сроки, суммы, названия, условия",
    )
    emotion: str = Field(max_length=60, description="Эмоция автора одним-двумя словами")


class ChainClassification(BaseModel):
    """Шаг 2: категория и intent с обоснованием решения."""

    category: RequestCategory = Field(description="Категория обращения")
    intent: str = Field(max_length=120, description="Намерение пользователя")
    reason: str = Field(max_length=200, description="Почему выбрана эта категория")


class StructuredFields(BaseModel):
    """Шаг 3: структурированная карточка обращения."""

    summary: str = Field(max_length=SUMMARY_MAX_LEN, description="Краткое резюме обращения")
    sentiment: Sentiment = Field(description="Тональность: positive, neutral или negative")
    urgency: Urgency = Field(description="Срочность: low, medium или high")
    key_points: list[str] = Field(min_length=3, max_length=3, description="Ровно три ключевые мысли")
    required_actions: list[str] = Field(
        min_length=1, max_length=3, description="Что нужно сделать в ответ, 1–3 действия"
    )

    @field_validator("key_points")
    @classmethod
    def check_key_points(cls, value: list[str]) -> list[str]:
        return _exactly_three(value)


class SelfCheckResult(BaseModel):
    """Шаг 5: проверка итогового ответа."""

    contradicts_input: bool = Field(description="Противоречит ли ответ исходному тексту")
    contradictions: list[str] = Field(max_length=5, description="Найденные противоречия")
    missing_details: list[str] = Field(
        max_length=5, description="Важные детали из текста, которые ответ не учёл"
    )
    passed: bool = Field(description="true, если противоречий нет и важное не потеряно")
    comment: str = Field(max_length=200, description="Короткое пояснение проверки")
