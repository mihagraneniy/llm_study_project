# experiment.py
import csv
import time
from pathlib import Path

from llm_client import analyze_text
from prompts import SYSTEM_PROMPTS

TEST_TEXTS = [
    (
        "ИИ-ассистенты всё чаще встраиваются в корпоративные процессы: "
        "от автоматизации ответов в поддержке до генерации кода. "
        "Компании отмечают сокращение времени на рутинные операции, "
        "но указывают на риски ошибок и необходимость человеческого контроля."
    ),
    (
        "Удалённая работа изменила требования к коммуникации. "
        "Команды стали чаще использовать асинхронные инструменты, "
        "а встречи планируют только при необходимости. "
        "При этом часть сотрудников отмечает размытие границ рабочего времени."
    ),
    (
        "Переход на микросервисы упрощает масштабирование отдельных компонентов, "
        "но усложняет отладку и требует зрелой инфраструктуры наблюдаемости. "
        "Многие команды начинают с монолита и выделяют сервисы постепенно."
    ),
    (
        "Квантовые вычисления обещают ускорить решение задач оптимизации и "
        "моделирования молекул. Однако современные квантовые процессоры "
        "подвержены ошибкам и требуют экстремально низких температур, "
        "что ограничивает их практическое применение."
    ),
    (
        "Электрификация транспорта снижает выбросы в городах, но создаёт нагрузку "
        "на электросети. Для массового перехода нужны не только зарядные станции, "
        "но и умное управление потреблением, чтобы избежать пиковых перегрузок."
    ),
]

PROMPT_KEYS = list(SYSTEM_PROMPTS.keys())

def evaluate(result: dict) -> dict:
    """Считает метрики по одному ответу модели."""
    summary = result.get("summary", "")
    key_points = result.get("key_points", [])
    response = result.get("response", "")

    return {
        "summary_len": len(summary),
        "key_points_count": len(key_points),
        "response_len": len(response),
        "key_points_ok": len(key_points) == 3,
        "summary_within_limit": len(summary) <= 200,
        "response_within_limit": len(response) <= 150,
    }

def main() -> None:
    rows = []

    for prompt_key in PROMPT_KEYS:
        print(f"\n=== Вариант промпта: {prompt_key} ===")
        for idx, text in enumerate(TEST_TEXTS, 1):
            try:
                out = analyze_text(text, prompt_key=prompt_key)
                metrics = evaluate(out["result"])
                rows.append({
                    "prompt_key": prompt_key,
                    "text_id": idx,
                    "elapsed_sec": round(out["elapsed"], 3),
                    **metrics,
                })
                print(
                    f"  Текст {idx}: summary={metrics['summary_len']} симв., "
                    f"key_points={metrics['key_points_count']}, "
                    f"response={metrics['response_len']} симв., "
                    f"время={out['elapsed']:.2f} с"
                )
            except Exception as exc:
                print(f"  Текст {idx}: ОШИБКА — {exc}")
                rows.append({
                    "prompt_key": prompt_key,
                    "text_id": idx,
                    "elapsed_sec": None,
                    "error": str(exc),
                })

    # Сохраняем CSV
    output = Path("experiment_results.csv")
    fieldnames = [
        "prompt_key", "text_id", "elapsed_sec",
        "summary_len", "key_points_count", "response_len",
        "key_points_ok", "summary_within_limit", "response_within_limit",
        "error",
    ]
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nРезультаты сохранены в {output.resolve()}")

    # Сводка по вариантам
    print("\n=== Сводка ===")
    for key in PROMPT_KEYS:
        subset = [r for r in rows if r["prompt_key"] == key and "error" not in r]
        if not subset:
            print(f"{key}: нет успешных ответов")
            continue
        avg_summary = sum(r["summary_len"] for r in subset) / len(subset)
        avg_response = sum(r["response_len"] for r in subset) / len(subset)
        ok_points = sum(r["key_points_ok"] for r in subset)
        ok_summary = sum(r["summary_within_limit"] for r in subset)
        ok_response = sum(r["response_within_limit"] for r in subset)
        print(
            f"{key}: средняя длина summary={avg_summary:.0f}, "
            f"средняя длина response={avg_response:.0f}, "
            f"key_points=3 в {ok_points}/{len(subset)} случаях, "
            f"summary в лимите {ok_summary}/{len(subset)}, "
            f"response в лимите {ok_response}/{len(subset)}"
        )

if __name__ == "__main__":
    main()