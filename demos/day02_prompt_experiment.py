"""День 2. Сравнение вариантов system prompt на одних и тех же текстах.

Запуск: python -m demos.day02_prompt_experiment
Вывод по эксперименту: docs/day02_prompt_comparison.md
"""
import csv
import time

from demos._common import OUTPUT_DIR, header, load_data
from llm_pipeline.analyzer import analyze_basic
from llm_pipeline.errors import LLMError
from llm_pipeline.logging_config import setup_logging
from llm_pipeline.prompts.analysis import SYSTEM_PROMPTS
from llm_pipeline.schemas import ANSWER_MAX_LEN, SUMMARY_MAX_LEN, BasicAnalysis

FIELDNAMES = [
    "prompt_key", "text_id", "elapsed_sec",
    "summary_len", "key_points_count", "response_len",
    "key_points_ok", "summary_within_limit", "response_within_limit",
    "hit_summary_limit", "hit_response_limit",
    "error",
]


def evaluate(result: BasicAnalysis) -> dict:
    """Метрики по одному ответу. hit_*_limit — ответ упёрся ровно в лимит (вероятно, обрезан)."""
    summary_len = len(result.summary)
    response_len = len(result.response)
    return {
        "summary_len": summary_len,
        "key_points_count": len(result.key_points),
        "response_len": response_len,
        "key_points_ok": len(result.key_points) == 3,
        "summary_within_limit": summary_len <= SUMMARY_MAX_LEN,
        "response_within_limit": response_len <= ANSWER_MAX_LEN,
        "hit_summary_limit": summary_len == SUMMARY_MAX_LEN,
        "hit_response_limit": response_len == ANSWER_MAX_LEN,
    }


def print_summary(rows: list[dict]) -> None:
    header("Сводка")
    for key in SYSTEM_PROMPTS:
        ok = [r for r in rows if r["prompt_key"] == key and not r.get("error")]
        total = sum(1 for r in rows if r["prompt_key"] == key)
        if not ok:
            print(f"{key}: нет успешных ответов")
            continue
        avg = lambda field: sum(r[field] for r in ok) / len(ok)  # noqa: E731
        hits = sum(r["hit_summary_limit"] or r["hit_response_limit"] for r in ok)
        print(
            f"{key}: успешно {len(ok)}/{total}, "
            f"ср. summary={avg('summary_len'):.0f}, ср. response={avg('response_len'):.0f}, "
            f"упёрлись в лимит {hits}/{len(ok)}, ср. время={avg('elapsed_sec'):.2f} с"
        )


def main() -> None:
    setup_logging()
    texts = load_data("articles.json")
    rows = []

    for prompt_key in SYSTEM_PROMPTS:
        header(f"Вариант промпта: {prompt_key}")
        for idx, text in enumerate(texts, 1):
            row = {"prompt_key": prompt_key, "text_id": idx}
            started = time.perf_counter()
            try:
                result = analyze_basic(text, prompt_key=prompt_key)
            except LLMError as exc:
                row["error"] = f"{getattr(exc, 'reason', type(exc).__name__)}: {exc}"
                print(f"  Текст {idx}: ОШИБКА — {row['error']}")
            else:
                row["elapsed_sec"] = round(time.perf_counter() - started, 3)
                row.update(evaluate(result))
                print(
                    f"  Текст {idx}: summary={row['summary_len']} симв., "
                    f"response={row['response_len']} симв., время={row['elapsed_sec']:.2f} с"
                )
            rows.append(row)

    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / "day02_prompt_experiment.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    print_summary(rows)
    print(f"\nРезультаты сохранены в {path}")


if __name__ == "__main__":
    main()
