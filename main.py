# main.py
import json
from pathlib import Path
from llm_client import analyze_text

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
]

def main() -> None:
    results = []
    for i, text in enumerate(TEST_TEXTS, 1):
        print(f"\n===== Текст {i} =====")
        try:
            result = analyze_text(text)
        except Exception as exc:
            print(f"Ошибка при обработке текста {i}: {exc}")
            continue

        print("SUMMARY:", result["summary"])
        print("KEY POINTS:")
        for point in result["key_points"]:
            print("  -", point)
        print("RESPONSE:", result["response"])

        results.append({"text_id": i, "source_text": text, "result": result})

    output_path = Path("results.json")
    output_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\nРезультаты сохранены в {output_path.resolve()}")

if __name__ == "__main__":
    main()