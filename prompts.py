# prompts.py (дополнение к предыдущему дню)

SYSTEM_PROMPT_V3 = (
    "Ты — аналитический ассистент. Проанализируй текст и верни результат "
    "строго в соответствии с переданной JSON-схемой. "
    "Не добавляй markdown-обёртку, комментарии или текст вне JSON. "
    "Поля: summary — краткое резюме; category — одна из категорий схемы; "
    "sentiment — тональность; key_points — ровно 3 ключевые мысли; "
    "final_answer — короткий итоговый ответ."
)

USER_TEMPLATE = (
    "Проанализируй текст ниже.\n\n"
    "Текст:\n{text}"
)


def build_user_prompt(text: str) -> str:
    return USER_TEMPLATE.format(text=text)