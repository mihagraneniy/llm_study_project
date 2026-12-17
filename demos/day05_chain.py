"""День 5. Многошаговая цепочка: extract -> classify -> fields -> answer -> self-check.

Запуск:
  python -m demos.day05_chain               # все примеры из data/requests.json
  python -m demos.day05_chain --limit 3     # первые 3 примера
  python -m demos.day05_chain --verbose     # плюс подробный лог каждого вызова
"""
import argparse
from collections import Counter

from demos._common import header, load_data, save_json
from llm_pipeline.chain import run_chain
from llm_pipeline.logging_config import setup_logging
from llm_pipeline.report import format_result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=None, help="сколько примеров обработать")
    parser.add_argument("--verbose", action="store_true", help="подробный лог шагов")
    args = parser.parse_args()
    setup_logging(args.verbose)

    cases = load_data("requests.json")[: args.limit]
    results = []

    for idx, case in enumerate(cases, 1):
        header(f"Пример {idx}")
        print(f"Текст: {case['text']}")
        result = run_chain(case["text"])
        print(format_result(result))
        category = result.classification.category if result.classification else None
        results.append({
            "text_id": idx,
            "expected_category": case["expected_category"],
            "category_matched": category == case["expected_category"],
            **result.model_dump(),
        })

    header("Итог")
    print("Статусы:", dict(Counter(r["status"] for r in results)))
    print(f"Категория верна: {sum(r['category_matched'] for r in results)}/{len(results)}")
    checked = [r for r in results if r["self_check"]]
    print(f"Self-check пройден: {sum(r['self_check']['passed'] for r in checked)}/{len(checked)}")
    print(f"С перегенерацией: {sum(r['revisions'] > 0 for r in results)}")
    urgency = Counter(r["structured_fields"]["urgency"] for r in results if r["structured_fields"])
    print("Срочность:", dict(urgency))
    path = save_json("day05_results.json", results)
    print(f"Результаты сохранены в {path}")


if __name__ == "__main__":
    main()
