# models.py
from typing import Literal
from pydantic import BaseModel, Field, field_validator


Category = Literal["tech", "business", "science", "other"]
Sentiment = Literal["positive", "neutral", "negative"]


class AnalysisResult(BaseModel):
    """Структура ответа модели. Используется и для JSON Schema, и для валидации."""

    summary: str = Field(
        max_length=200,
        description="Краткое резюме текста, не более 200 символов",
    )
    category: Category = Field(
        description="Категория текста: tech, business, science или other",
    )
    sentiment: Sentiment = Field(
        description="Тональность: positive, neutral или negative",
    )
    key_points: list[str] = Field(
        min_length=3,
        max_length=3,
        description="Ровно три ключевые мысли",
    )
    final_answer: str = Field(
        max_length=150,
        description="Короткий итоговый ответ, не более 150 символов",
    )

    @field_validator("key_points")
    @classmethod
    def key_points_not_empty(cls, value: list[str]) -> list[str]:
        cleaned = [point.strip() for point in value if point and point.strip()]
        if len(cleaned) != 3:
            raise ValueError("key_points должен содержать ровно 3 непустые строки")
        return cleaned