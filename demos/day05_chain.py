"""День 5. Многошаговая цепочка: extract -> classify -> fields -> answer -> self-check.

Запуск:
  python -m demos.day05_chain               # все примеры из data/requests.json
  python -m demos.day05_chain --limit 3     # первые 3 примера
  python -m demos.day05_chain --verbose     # плюс подробный лог каждого вызова
"""
import argparse
from collections import Counter

from demos._common import header, load_data, save_json
from llm_pipeline.chain import ChainResult, run_chain
from llm_pipeline.logging_config import setup_logging


def print_trace(result: ChainResult) -> None:
    m, c, f, s = result.meaning, result.classification, result.structured_fields, result.self_check
    if m:
        print(f"[1 extract]   тема: {m.main_topic}")
        print(f"              цель: {m.user_goal}; эмоция: {m.emotion}")
        print(f"              детали: {'; '.join(m.important_details) or '-'}")
    if c:
        print(f"[2 classify]  {c.category} / {c.intent}")
        print(f"              почему: {c.reason}")
    if f:
        print(f"[3 fields]    {f.sentiment}, срочность {f.urgency}: {f.summary}")
        for point in f.key_points:
            print(f"              - {point}")
        print(f"              действия: {'; '.join(f.required_actions)}")
    print(f"[4 answer]    {result.final_answer}")
    if s:
        status = "PASS" if s.passed else "FAIL"
        print(f"[5 check]     {status} (перегенераций: {result.revisions}) — {s.comment}")
        for item in s.contradictions:
            print(f"              противоречие: {item}")
        for item in s.missing_details:
            print(f"              потеряно: {item}")
    print(f"СТАТУС: {result.status}")
    for item in result.warnings:
        print(f"  предупреждение: {item}")
    for item in result.errors:
        print(f"  ошибка: {item}")
    total = sum(t.elapsed_sec for t in result.trace)
    print(f"  шагов: {len(result.trace)}, время: {total:.1f} с")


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
        print_trace(result)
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
