"""Единая настройка логов. Вызывается только из точек входа (демо), не из библиотеки."""
import logging

FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"


def setup_logging(verbose: bool = False) -> None:
    """WARNING и выше — всегда (повторы, починки, сбои); INFO — с verbose (каждый шаг)."""
    logging.basicConfig(level=logging.INFO if verbose else logging.WARNING, format=FORMAT, datefmt="%H:%M:%S")
    # Библиотеки HTTP слишком многословны на INFO.
    for noisy in ("httpx", "httpx2", "gigachat"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def preview(text: str, limit: int = 50) -> str:
    """Короткий фрагмент текста для лога: пользовательский текст целиком в лог не пишем."""
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + f"… ({len(text)} симв.)"
