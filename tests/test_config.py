"""Настройки из переменных окружения."""
import pytest

from llm_pipeline.config import get_settings


def test_missing_credentials_give_clear_error(monkeypatch):
    monkeypatch.delenv("GIGACHAT_CREDENTIALS", raising=False)
    with pytest.raises(RuntimeError, match="GIGACHAT_CREDENTIALS"):
        get_settings()


def test_defaults(monkeypatch):
    monkeypatch.setenv("GIGACHAT_CREDENTIALS", "test-key")
    for name in ("GIGACHAT_MODEL", "GIGACHAT_VERIFY_SSL", "GIGACHAT_TIMEOUT"):
        monkeypatch.delenv(name, raising=False)
    settings = get_settings()
    assert settings.credentials == "test-key"
    assert settings.model == "GigaChat-2-Max"
    assert settings.verify_ssl_certs is False
    assert settings.timeout == 30.0
