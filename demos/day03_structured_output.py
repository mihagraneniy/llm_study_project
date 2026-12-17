"""День 3. Structured output, валидация Pydantic-схемой и обработка сломанного JSON.

Запуск:
  python -m demos.day03_structured_output            # офлайн-проверки + запросы к модели
  python -m demos.day03_structured_output --offline  # только офлайн-проверки, без API
"""
import sys
from collections import Counter

from demos._common import header, load_data, save_json
from llm_pipeline.analyzer import analyze_structured
from llm_pipeline.errors import LLMError, LLMOutputError
from llm_pipeline.logging_config import setup_logging
from llm_pipeline.parsing import parse_model
from llm_pipeline.schemas import AnalysisResult

SENTIMENT_ICON = {"positive": "(+)", "neutral": "(=)", "negative": "(-)"}


def check_broken_responses() -> None:
    """Прогоняет заранее сломанные ответы модели через валидацию — без вызова API."""
    header("Офлайн-проверка: сломанные ответы модели")
    for case in load_data("broken_responses.json"):
        try:
            parse_model(case["raw"], AnalysisResult)
        except LLMOutputError as exc:
            print(f"[{case['name']}] отклонён\n{exc.describe()}\n")
        else:
            print(f"[{case['name']}] принят\n")


def run_live() -> None:
    texts = load_data("news.json")
    results, failed = [], 0

    for idx, text in enumerate(texts, 1):
        header(f"Текст {idx}")
        print(text)
        try:
            analysis = analyze_structured(text)
        except LLMError as exc:
            failed += 1
            print(f"ОШИБКА: {exc.describe()}")
            continue

        print(f"{SENTIMENT_ICON[analysis.sentiment]} [{analysis.category}] {analysis.summary}")
        for point in analysis.key_points:
            print(f"  - {point}")
        print(f"Итог: {analysis.final_answer}")
        results.append({"text_id": idx, "source": text, "result": analysis.model_dump()})

    # Поля structured output используются для отчёта, а не только печатаются.
    header("Отчёт")
    print("По темам:", dict(Counter(r["result"]["category"] for r in results)))
    print("По тональности:", dict(Counter(r["result"]["sentiment"] for r in results)))
    alerts = [r for r in results if r["result"]["sentiment"] == "negative"]
    print(f"Требуют внимания (negative): {len(alerts)}")
    for r in alerts:
        print(f"  - текст {r['text_id']}: {r['result']['final_answer']}")
    print(f"Успешно: {len(results)}/{len(texts)}, ошибок: {failed}")

    path = save_json("day03_results.json", results)
    print(f"Результаты сохранены в {path}")


def main() -> None:
    setup_logging()
    check_broken_responses()
    if "--offline" not in sys.argv:
        run_live()


if __name__ == "__main__":
    main()
