# router.py
from routes import ROUTING_PROMPTS, ANSWER_LIMIT_PROMPT
from llm_client import classify, generate_response
from schemas import ClassificationResult, GeneratedResponse


def route(text: str) -> dict:
    """
    Полный пайплайн:
      1) классификация (category + intent)
      2) выбор промпта по категории
      3) генерация ответа
    """
    classification: ClassificationResult = classify(text)
    system_prompt = ROUTING_PROMPTS[classification.category] + ANSWER_LIMIT_PROMPT

    generated: GeneratedResponse = generate_response(
        text=text,
        category=classification.category,
        intent=classification.intent,
        system_prompt=system_prompt,
    )

    return {
        "category": classification.category,
        "intent": classification.intent,
        "response": generated.response,
        "system_prompt_used": system_prompt,  # для наглядности routing
    }