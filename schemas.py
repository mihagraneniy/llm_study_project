# schemas.py
from pydantic import BaseModel, Field
from routes import Category


class ClassificationResult(BaseModel):
    """Результат первого шага: категория и intent."""

    category: Category = Field(description="Категория обращения")
    intent: str = Field(
        max_length=120,
        description="Краткое описание намерения пользователя",
    )


class GeneratedResponse(BaseModel):
    """Результат второго шага: готовый ответ пользователю."""

    response: str = Field(
        max_length=400,
        description="Ответ пользователю с учётом категории",
    )