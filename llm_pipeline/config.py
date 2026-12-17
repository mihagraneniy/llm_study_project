"""Настройки подключения к LLM из переменных окружения (.env)."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    credentials: str
    scope: str
    model: str
    base_url: str
    verify_ssl_certs: bool
    timeout: float


def get_settings() -> Settings:
    credentials = os.getenv("GIGACHAT_CREDENTIALS")
    if not credentials:
        raise RuntimeError(
            "Не задана переменная GIGACHAT_CREDENTIALS. "
            "Скопируйте .env.example в .env и укажите ключ."
        )
    return Settings(
        credentials=credentials,
        scope=os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS"),
        model=os.getenv("GIGACHAT_MODEL", "GigaChat-2-Max"),
        base_url=os.getenv("GIGACHAT_BASE_URL", "https://api.giga.chat/v1"),
        # Сертификаты Минцифры обычно не установлены в системе,
        # поэтому по умолчанию проверка отключена. Включается GIGACHAT_VERIFY_SSL=1.
        verify_ssl_certs=os.getenv("GIGACHAT_VERIFY_SSL", "0") == "1",
        timeout=float(os.getenv("GIGACHAT_TIMEOUT", "30")),
    )
