"""Fallback-промпт: просьба исправить ответ, не прошедший валидацию (день 6)."""

REPAIR_USER_TEMPLATE = (
    "{task}\n\n"
    "---\n"
    "Твой предыдущий ответ не прошёл проверку.\n"
    "Предыдущий ответ:\n{raw}\n\n"
    "Что исправить:\n{problems}\n\n"
    "Верни только исправленный JSON строго по схеме, без пояснений и markdown."
)

PROBLEM_EMPTY = "Ответ был пустым. Заполни все поля схемы."
PROBLEM_NOT_JSON = "Ответ не является валидным JSON. Верни один JSON-объект."
PROBLEM_STRING_TOO_LONG = "Поле «{field}» слишком длинное: сократи до {limit} символов, сохранив смысл."
PROBLEM_LIST_TOO_LONG = "В поле «{field}» слишком много элементов: оставь не более {limit}."
PROBLEM_LIST_TOO_SHORT = "В поле «{field}» слишком мало элементов: нужно не менее {limit}."
PROBLEM_MISSING = "Нет обязательного поля «{field}»: добавь его."
PROBLEM_LITERAL = "Поле «{field}» должно быть одним из значений: {expected}."
PROBLEM_OTHER = "Поле «{field}»: {msg}."
