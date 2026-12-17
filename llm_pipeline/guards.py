"""Ограничения на входной текст (день 6)."""
import logging

from llm_pipeline.errors import InputTextError

logger = logging.getLogger(__name__)

MAX_INPUT_CHARS = 4000


def prepare_input(text: str, *, max_chars: int = MAX_INPUT_CHARS) -> tuple[str, list[str]]:
    """Проверяет вход и возвращает (текст для модели, предупреждения).

    Пустой текст отклоняем: отвечать не на что, а запрос стоит денег.
    Длинный текст обрезаем, а не отклоняем: обращение с длинной историей всё равно
    нужно обработать, а суть обычно в начале. Факт обрезки попадает в предупреждения.
    """
    cleaned = (text or "").strip()
    if not cleaned:
        raise InputTextError("Пустой входной текст: обрабатывать нечего.")

    warnings = []
    if len(cleaned) > max_chars:
        warnings.append(f"Вход обрезан с {len(cleaned)} до {max_chars} символов.")
        logger.warning(warnings[-1])
        cleaned = cleaned[:max_chars]
    return cleaned, warnings
