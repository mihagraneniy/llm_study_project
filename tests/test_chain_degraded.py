"""Цепочка при частичных сбоях (день 6): весь стек, подменён только HTTP-запрос."""
import pytest

from demos.day06_failures import SCENARIOS, run_scenario
from llm_pipeline import client
from llm_pipeline.chain import run_chain
from llm_pipeline.fakes import FakeAPI
from llm_pipeline.prompts.routing import FALLBACK_ANSWERS, FALLBACK_CATEGORY

TEXT = "Списали деньги дважды за одну подписку."


@pytest.fixture
def fake_api(monkeypatch):
    def install(**kwargs) -> FakeAPI:
        fake = FakeAPI(**kwargs)
        monkeypatch.setattr(client, "_call_api", fake)
        monkeypatch.setattr(client, "RETRY_BASE_DELAY", 0.0)
        return fake
    return install


def test_happy_path_is_ok(fake_api):
    fake_api()
    result = run_chain(TEXT)
    assert result.status == "ok" and not result.errors


def test_classify_failure_uses_fallback_category(fake_api):
    fake_api(always={"ChainClassification": "мусор"})
    result = run_chain(TEXT)
    assert result.status == "degraded"
    assert result.classification.category == FALLBACK_CATEGORY
    assert any("2_classify" in e for e in result.errors)


def test_self_check_failure_keeps_answer(fake_api):
    fake_api(always={"SelfCheckResult": "мусор"})
    result = run_chain(TEXT)
    assert result.status == "degraded"
    assert result.self_check is None
    assert result.final_answer and result.final_answer not in FALLBACK_ANSWERS.values()


def test_errors_are_never_raised(fake_api):
    fake_api(always={name: ConnectionError("down") for name in [
        "MeaningExtraction", "ChainClassification", "StructuredFields", "GeneratedResponse", "SelfCheckResult",
    ]})
    result = run_chain(TEXT)  # не бросает
    assert result.status == "failed"


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_demo_scenarios(monkeypatch, scenario):
    ok, fake = run_scenario(scenario)
    assert ok, (scenario.result.status, fake.calls, scenario.result.errors)
