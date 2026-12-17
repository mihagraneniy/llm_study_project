"""День 4. Классификация обращений и routing ответа по категории.

Запуск: python -m demos.day04_routing
"""
from collections import Counter

from demos._common import header, load_data, save_json
from llm_pipeline.errors import LLMError
from llm_pipeline.logging_config import setup_logging
from llm_pipeline.router import route


def main() -> None:
    setup_logging()
    cases = load_data("requests.json")
    results = []

    for idx, case in enumerate(cases, 1):
        text, expected = case["text"], case["expected_category"]
        header(f"Пример {idx}")
        print(f"Текст: {text}")
        print(f"Ожидаемая категория: {expected}")
        try:
            out = route(text)
        except LLMError as exc:
            print(f"ОШИБКА: {exc.describe()}")
            continue

        mark = "OK" if out.category == expected else "MISS"
        print(f"Определённая категория: {out.category} {mark}")
        print(f"Intent: {out.intent}")
        print(f"Промпт: {out.system_prompt_used[:80]}...")
        print(f"Ответ: {out.response}")
        results.append({
            "text_id": idx,
            "source_text": text,
            "expected_category": expected,
            "category": out.category,
            "intent": out.intent,
            "response": out.response,
            "category_matched": out.category == expected,
        })

    header("Итог")
    matched = sum(r["category_matched"] for r in results)
    print(f"Категория определена верно: {matched}/{len(results)}")
    print("Распределение:", dict(Counter(r["category"] for r in results)))
    path = save_json("day04_results.json", results)
    print(f"Результаты сохранены в {path}")


if __name__ == "__main__":
    main()
