# prompts.py

SYSTEM_PROMPT = (
    "Ты — аналитический ассистент. По тексту пользователя верни JSON "
    "с тремя полями: summary (краткое резюме), key_points (ровно 3 ключевые мысли), "
    "response (короткий полезный ответ или вывод). Отвечай только JSON, без пояснений."
)

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "Краткое резюме текста"},
        "key_points": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Ровно три ключевые мысли",
            "minItems": 3,
            "maxItems": 3,
        },
        "response": {"type": "string", "description": "Короткий полезный ответ"},
    },
    "required": ["summary", "key_points", "response"],
    "additionalProperties": False,
}

def build_user_prompt(text: str) -> str:
    return f"Проанализируй текст:\n\n{text}"