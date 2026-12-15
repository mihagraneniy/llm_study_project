"""Многошаговая цепочка обработки обращения: день 5.

extract meaning -> classify -> build structured fields -> generate answer -> self-check
Если self-check не пройден, ответ один раз перегенерируется с замечаниями проверки.
"""
import json
import logging
import time
from typing import Any, TypeVar

from pydantic import BaseModel

from llm_pipeline.client import chat_json
from llm_pipeline.parsing import parse_model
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


class StepTrace(BaseModel):
    step: str
    elapsed_sec: float
    output: dict[str, Any]


class ChainResult(BaseModel):
    text: str
    meaning: MeaningExtraction
    classification: ChainClassification
    structured_fields: StructuredFields
    final_answer: str
    self_check: SelfCheckResult
    revisions: int
    trace: list[StepTrace]


def _to_context(**parts: BaseModel) -> str:
    """Сериализует результаты предыдущих шагов для передачи в следующий промпт."""
    payload = {name: model.model_dump() for name, model in parts.items()}
    return json.dumps(payload, ensure_ascii=False, indent=2)


class _Runner:
    """Выполняет шаги, замеряет время и пишет трассировку."""

    def __init__(self) -> None:
        self.trace: list[StepTrace] = []

    def run(self, step: str, system_prompt: str, user_prompt: str, schema: type[ModelT]) -> ModelT:
        logger.info("[%s] старт", step)
        started = time.perf_counter()
        result = parse_model(chat_json(system_prompt, user_prompt, schema), schema)
        elapsed = round(time.perf_counter() - started, 3)
        output = result.model_dump()
        self.trace.append(StepTrace(step=step, elapsed_sec=elapsed, output=output))
        logger.info("[%s] %.2f с -> %s", step, elapsed, json.dumps(output, ensure_ascii=False))
        return result


def run_chain(text: str) -> ChainResult:
    runner = _Runner()

    # 1. Extract meaning
    meaning = runner.run(
        "1_extract",
        EXTRACT_SYSTEM_PROMPT,
        STEP_USER_TEMPLATE.format(text=text, context="(нет)"),
        MeaningExtraction,
    )

    # 2. Classify: видит смысл из шага 1
    classification = runner.run(
        "2_classify",
        CLASSIFY_SYSTEM_PROMPT,
        STEP_USER_TEMPLATE.format(text=text, context=_to_context(meaning=meaning)),
        ChainClassification,
    )

    # 3. Structured fields: видит шаги 1–2
    fields = runner.run(
        "3_fields",
        FIELDS_SYSTEM_PROMPT,
        STEP_USER_TEMPLATE.format(
            text=text, context=_to_context(meaning=meaning, classification=classification)
        ),
        StructuredFields,
    )

    # 4. Final answer: промпт выбирается routing'ом дня 4 по категории из шага 2,
    #    в контекст передаются результаты шагов 1–3.
    answer_prompt = select_prompt(classification.category)
    context = _to_context(meaning=meaning, classification=classification, fields=fields)
    answer = runner.run(
        "4_answer",
        answer_prompt,
        ANSWER_USER_TEMPLATE.format(text=text, context=context),
        GeneratedResponse,
    )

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
        if check.passed or revisions >= MAX_REVISIONS:
            break
        revisions += 1
        logger.warning("[self_check] не пройден: %s — перегенерирую ответ", check.comment)
        feedback = "\n".join(
            [f"- противоречие: {c}" for c in check.contradictions]
            + [f"- потеряно: {m}" for m in check.missing_details]
            + [f"- комментарий: {check.comment}"]
        )
        answer = runner.run(
            f"4_answer_r{revisions}",
            answer_prompt,
            REVISION_USER_TEMPLATE.format(
                text=text, context=context, previous_answer=answer.response, feedback=feedback
            ),
            GeneratedResponse,
        )

    return ChainResult(
        text=text,
        meaning=meaning,
        classification=classification,
        structured_fields=fields,
        final_answer=answer.response,
        self_check=check,
        revisions=revisions,
        trace=runner.trace,
    )
