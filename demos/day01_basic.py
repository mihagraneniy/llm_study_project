"""День 1. Базовый pipeline: summary, 3 ключевые мысли, короткий ответ.

Запуск: python -m demos.day01_basic
"""
from demos._common import header, load_data, save_json
from llm_pipeline.analyzer import analyze_basic
from llm_pipeline.errors import LLMError
from llm_pipeline.logging_config import setup_logging
from llm_pipeline.prompts.analysis import BEST_PROMPT_KEY


def main() -> None:
    setup_logging()
    texts = load_data("articles.json")
    results = []

    for idx, text in enumerate(texts, 1):
        header(f"Текст {idx}")
        print(text)
        try:
            analysis = analyze_basic(text, prompt_key=BEST_PROMPT_KEY)
        except LLMError as exc:
            print(f"ОШИБКА: {exc.describe()}")
            continue

        print(f"\nSummary: {analysis.summary}")
        print("Ключевые мысли:")
        for point in analysis.key_points:
            print(f"  - {point}")
        print(f"Ответ: {analysis.response}")
        results.append({"text_id": idx, "source_text": text, "result": analysis.model_dump()})

    path = save_json("day01_results.json", results)
    print(f"\nОбработано {len(results)}/{len(texts)}. Результаты: {path}")


if __name__ == "__main__":
    main()
