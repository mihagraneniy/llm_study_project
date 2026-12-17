"""Ограничения на входной текст (день 6)."""
import pytest

from llm_pipeline import client
from llm_pipeline.chain import run_chain
from llm_pipeline.errors import InputTextError
from llm_pipeline.fakes import FakeAPI
from llm_pipeline.guards import prepare_input


@pytest.mark.parametrize("text", ["", "   ", "\n\t", None])
def test_empty_input_is_rejected(text):
    with pytest.raises(InputTextError):
        prepare_input(text)


def test_long_input_is_truncated_with_warning():
    text, warnings = prepare_input("а" * 50, max_chars=10)
    assert text == "а" * 10
    assert warnings and "обрезан" in warnings[0]


def test_normal_input_passes_unchanged():
    assert prepare_input("  привет  ") == ("привет", [])


def test_chain_does_not_call_api_on_empty_input(monkeypatch):
    fake = FakeAPI()
    monkeypatch.setattr(client, "_call_api", fake)
    result = run_chain("   ")
    assert result.status == "failed"
    assert fake.calls == []
