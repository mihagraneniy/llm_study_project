"""Анализ текста: дни 1–3."""
from llm_pipeline.client import chat_json
from llm_pipeline.parsing import parse_model
from llm_pipeline.prompts.analysis import (
    BEST_PROMPT_KEY,
    STRUCTURED_SYSTEM_PROMPT,
    SYSTEM_PROMPTS,
    build_user_prompt,
)
from llm_pipeline.schemas import AnalysisResult, BasicAnalysis


def analyze_basic(text: str, prompt_key: str = BEST_PROMPT_KEY) -> BasicAnalysis:
    """Дни 1–2: summary, 3 ключевые мысли и короткий ответ."""
    if prompt_key not in SYSTEM_PROMPTS:
        raise ValueError(f"Неизвестный вариант промпта: {prompt_key}")
    raw = chat_json(SYSTEM_PROMPTS[prompt_key], build_user_prompt(text), BasicAnalysis)
    return parse_model(raw, BasicAnalysis)


def analyze_structured(text: str) -> AnalysisResult:
    """День 3: полный structured output с категорией и тональностью."""
    raw = chat_json(STRUCTURED_SYSTEM_PROMPT, build_user_prompt(text), AnalysisResult)
    return parse_model(raw, AnalysisResult)
