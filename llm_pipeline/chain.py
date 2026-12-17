"""Многошаговая цепочка обработки обращения: дни 5–6.

extract meaning -> classify -> build structured fields -> generate answer -> self-check
Если self-check не пройден, ответ один раз перегенерируется с замечаниями проверки.

День 6: run_chain не бросает исключений. Упавший шаг заменяется запасным значением,
а результат помечается статусом:
  ok        — все шаги прошли;
  degraded  — часть шагов упала, но ответ пользователю есть;
  failed    — обработать не удалось, пользователю уходит FAILED_ANSWER.
"""
import json
import logging
import time
from typing import Any, Literal, TypeVar

from pydantic import BaseModel

from llm_pipeline.errors import LLMError
from llm_pipeline.guards import prepare_input
from llm_pipeline.logging_config import preview
from llm_pipeline.prompts.chain import (
    ANSWER_USER_TEMPLATE,
    CLASSIFY_SYSTEM_PROMPT,
    EXTRACT_SYSTEM_PROMPT,
    FIELDS_SYSTEM_PROMPT,
    REVISION_USER_TEMPLATE,
    SELF_CHECK_SYSTEM_PROMPT,
    SELF_CHECK_USER_TEMPLATE,
    STEP_USER_TEMPLATE,
)
from llm_pipeline.prompts.routing import FAILED_ANSWER, FALLBACK_ANSWERS, FALLBACK_CATEGORY
from llm_pipeline.repair import call_validated
from llm_pipeline.router import select_prompt
from llm_pipeline.schemas import (
    ChainClassification,
    GeneratedResponse,
    MeaningExtraction,
    SelfCheckResult,
    StructuredFields,
)

logger = logging.getLogger(__name__)

ModelT = TypeVar("ModelT", bound=BaseModel)

MAX_REVISIONS = 1

Status = Literal["ok", "degraded", "failed"]


class StepTrace(BaseModel):
    step: str
    elapsed_sec: float
    output: dict[str, Any] | None = None
    error: str | None = None


class ChainResult(BaseModel):
    text: str
    status: Status
    final_answer: str
    meaning: MeaningExtraction | None = None
    classification: ChainClassification | None = None
    structured_fields: StructuredFields | None = None
    self_check: SelfCheckResult | None = None
    revisions: int = 0
    errors: list[str] = []
    warnings: list[str] = []
    trace: list[StepTrace] = []


def _to_context(**parts: BaseModel | None) -> str:
    """Сериализует результаты предыдущих шагов; упавшие шаги (None) пропускаются."""
    payload = {name: model.model_dump() for name, model in parts.items() if model is not None}
    return json.dumps(payload, ensure_ascii=False, indent=2)


class _Runner:
    """Выполняет шаги, замеряет время, пишет трассировку и собирает ошибки."""

    def __init__(self) -> None:
        self.trace: list[StepTrace] = []
        self.errors: list[str] = []

    def run(self, step: str, system_prompt: str, user_prompt: str, schema: type[ModelT]) -> ModelT | None:
        """Возвращает результат шага или None, если шаг окончательно не удался."""
        logger.info("[%s] старт", step)
        started = time.perf_counter()
        try:
            result = call_validated(system_prompt, user_prompt, schema)
        except LLMError as exc:
            elapsed = round(time.perf_counter() - started, 3)
            message = f"{step}: {type(exc).__name__}: {exc}"
            self.errors.append(message)
            self.trace.append(StepTrace(step=step, elapsed_sec=elapsed, error=str(exc)))
            logger.error("[%s] не удался за %.2f с: %s", step, elapsed, exc)
            return None
        elapsed = round(time.perf_counter() - started, 3)
        output = result.model_dump()
        self.trace.append(StepTrace(step=step, elapsed_sec=elapsed, output=output))
        logger.info("[%s] %.2f с -> %s", step, elapsed, json.dumps(output, ensure_ascii=False))
        return result


def run_chain(text: str) -> ChainResult:
    try:
        text, warnings = prepare_input(text)
    except LLMError as exc:
        logger.error("Вход отклонён: %s", exc)
        return ChainResult(text=text or "", status="failed", final_answer=FAILED_ANSWER, errors=[str(exc)])

    logger.info("Цепочка: старт, вход %s", preview(text))
    runner = _Runner()

    def finish(status: Status, final_answer: str, **parts: Any) -> ChainResult:
        if status == "ok" and runner.errors:
            status = "degraded"
        logger.info("Цепочка: завершена со статусом %s", status)
        return ChainResult(
            text=text, status=status, final_answer=final_answer,
            errors=runner.errors, warnings=warnings, trace=runner.trace, **parts,
        )

    # 1. Extract meaning. Без него дальше идти не на чем.
    meaning = runner.run(
        "1_extract",
        EXTRACT_SYSTEM_PROMPT,
        STEP_USER_TEMPLATE.format(text=text, context="(нет)"),
        MeaningExtraction,
    )
    if meaning is None:
        return finish("failed", FAILED_ANSWER)

    # 2. Classify: видит смысл из шага 1. Не удалось — нейтральная категория.
    classification = runner.run(
        "2_classify",
        CLASSIFY_SYSTEM_PROMPT,
        STEP_USER_TEMPLATE.format(text=text, context=_to_context(meaning=meaning)),
        ChainClassification,
    )
    if classification is None:
        classification = ChainClassification(
            category=FALLBACK_CATEGORY, intent="unknown", reason="классификация не удалась"
        )
        warnings.append(f"Категория не определена, использована {FALLBACK_CATEGORY}.")

    # 3. Structured fields: видит шаги 1–2. Не удалось — идём дальше без карточки.
    fields = runner.run(
        "3_fields",
        FIELDS_SYSTEM_PROMPT,
        STEP_USER_TEMPLATE.format(
            text=text, context=_to_context(meaning=meaning, classification=classification)
        ),
        StructuredFields,
    )

    # 4. Final answer: промпт выбирается routing'ом по категории, контекст — шаги 1–3.
    answer_prompt = select_prompt(classification.category)
    context = _to_context(meaning=meaning, classification=classification, fields=fields)
    answer = runner.run(
        "4_answer",
        answer_prompt,
        ANSWER_USER_TEMPLATE.format(text=text, context=context),
        GeneratedResponse,
    )
    parts = dict(meaning=meaning, classification=classification, structured_fields=fields)
    if answer is None:
        warnings.append("Ответ сгенерировать не удалось, отправлен шаблонный ответ.")
        return finish("degraded", FALLBACK_ANSWERS[classification.category], **parts)

    # 5. Self-check (+ до MAX_REVISIONS исправлений)
    details = "\n".join(f"- {d}" for d in meaning.important_details) or "(нет)"
    revisions = 0
    while True:
        check = runner.run(
            "5_self_check" if revisions == 0 else f"5_self_check_r{revisions}",
            SELF_CHECK_SYSTEM_PROMPT,
            SELF_CHECK_USER_TEMPLATE.format(text=text, details=details, answer=answer.response),
            SelfCheckResult,
        )
        if check is None:
            warnings.append("Ответ не прошёл автоматическую проверку: шаг self-check не удался.")
            break
        if check.passed:
            break
        if revisions >= MAX_REVISIONS:
            warnings.append(f"Ответ не прошёл self-check и после {revisions} исправлений.")
            break
        revisions += 1
        logger.warning("[self_check] не пройден: %s — перегенерирую ответ", check.comment)
        feedback = "\n".join(
            [f"- противоречие: {c}" for c in check.contradictions]
            + [f"- потеряно: {m}" for m in check.missing_details]
            + [f"- комментарий: {check.comment}"]
        )
        revised = runner.run(
            f"4_answer_r{revisions}",
            answer_prompt,
            REVISION_USER_TEMPLATE.format(
                text=text, context=context, previous_answer=answer.response, feedback=feedback
            ),
            GeneratedResponse,
        )
        if revised is None:
            warnings.append("Исправить ответ не удалось, оставлен предыдущий вариант.")
            break
        answer = revised

    return finish("ok", answer.response, self_check=check, revisions=revisions, **parts)
