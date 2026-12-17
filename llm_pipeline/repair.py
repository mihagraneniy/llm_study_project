"""Вызов модели с валидацией и fallback-промптом для починки плохого ответа (день 6)."""
import logging
from typing import TypeVar

from pydantic import BaseModel

from llm_pipeline.client import chat_json
from llm_pipeline.errors import LLMOutputError
from llm_pipeline.parsing import parse_model
from llm_pipeline.prompts import repair as rp

logger = logging.getLogger(__name__)

ModelT = TypeVar("ModelT", bound=BaseModel)

REPAIR_ATTEMPTS = 1


def describe_problems(exc: LLMOutputError) -> list[str]:
    """Превращает ошибку валидации в конкретные инструкции для модели."""
    if exc.reason == "empty":
        return [rp.PROBLEM_EMPTY]
    if exc.reason == "json_decode":
        return [rp.PROBLEM_NOT_JSON]

    problems = []
    for err in exc.errors:
        field = ".".join(str(part) for part in err.get("loc", [])) or "ответ"
        ctx = err.get("ctx") or {}
        kind = err.get("type")
        if kind == "string_too_long":
            problems.append(rp.PROBLEM_STRING_TOO_LONG.format(field=field, limit=ctx.get("max_length")))
        elif kind == "too_long":
            problems.append(rp.PROBLEM_LIST_TOO_LONG.format(field=field, limit=ctx.get("max_length")))
        elif kind == "too_short":
            problems.append(rp.PROBLEM_LIST_TOO_SHORT.format(field=field, limit=ctx.get("min_length")))
        elif kind == "missing":
            problems.append(rp.PROBLEM_MISSING.format(field=field))
        elif kind == "literal_error":
            problems.append(rp.PROBLEM_LITERAL.format(field=field, expected=ctx.get("expected")))
        else:
            problems.append(rp.PROBLEM_OTHER.format(field=field, msg=err.get("msg")))
    return problems or [rp.PROBLEM_NOT_JSON]


def build_repair_prompt(task: str, exc: LLMOutputError) -> str:
    problems = "\n".join(f"- {p}" for p in describe_problems(exc))
    return rp.REPAIR_USER_TEMPLATE.format(task=task, raw=exc.raw[:2000] or "(пусто)", problems=problems)


def call_validated(
    system_prompt: str,
    user_prompt: str,
    schema: type[ModelT],
    *,
    repair_attempts: int = REPAIR_ATTEMPTS,
) -> ModelT:
    """chat_json + parse_model; при плохом ответе до repair_attempts попыток починки.

    Ошибки API (LLMAPIError) не чинятся здесь — их уже обработал retry в клиенте.
    """
    try:
        return parse_model(chat_json(system_prompt, user_prompt, schema), schema)
    except LLMOutputError as exc:
        error = exc

    for attempt in range(1, repair_attempts + 1):
        logger.warning(
            "%s: ответ не прошёл валидацию (%s), починка %d/%d",
            schema.__name__, error.reason, attempt, repair_attempts,
        )
        raw = chat_json(system_prompt, build_repair_prompt(user_prompt, error), schema)
        try:
            result = parse_model(raw, schema)
        except LLMOutputError as exc:
            error = exc
        else:
            logger.info("%s: ответ починен с попытки %d", schema.__name__, attempt)
            return result

    logger.error("%s: починить ответ не удалось: %s", schema.__name__, error)
    raise error
