# main.py
import json
from pathlib import Path

from router import route
from llm_client import LLMOutputError

TEST_CASES = [
    # support
    ("Не могу войти в личный кабинет: после ввода пароля страница просто обновляется.", "support"),
    ("Приложение падает при попытке загрузить файл больше 10 МБ. Что делать?", "support"),
    # feedback
    ("Пользуюсь вашим сервисом месяц, всё нравится, но хотелось бы тёмную тему.", "feedback"),
    ("Спасибо за быструю доставку! Упаковка могла бы быть попрочнее.", "feedback"),
    # complaint
    ("Заказ должен был прийти три дня назад, курьер не отвечает, деньги списали. Это возмутительно!", "complaint"),
    ("Списали деньги дважды за одну подписку. Верните средства немедленно.", "complaint"),
    # sales
    ("Сколько стоит подключение для команды из 20 человек?", "sales"),
    ("Есть ли у вас корпоративные тарифы и скидки при годовой оплате?", "sales"),
    # general_question
    ("Как работает двухфакторная аутентификация в вашем сервисе?", "general_question"),
    ("Можно ли экспортировать данные в CSV и есть ли ограничения по объёму?", "general_question"),
]


def main() -> None:
    results = []

    for idx, (text, expected_category) in enumerate(TEST_CASES, 1):
        print(f"\n===== Пример {idx} =====")
        print(f"Текст: {text}")
        print(f"Ожидаемая категория (для проверки): {expected_category}")

        try:
            out = route(text)
        except LLMOutputError as exc:
            print(f"ОШИБКА LLM: {exc}")
            print(f"  Причина: {exc.reason}")
            print(f"  Сырой ответ: {exc.raw!r}")
            continue

        print(f"Определённая категория: {out['category']}")
        print(f"Intent: {out['intent']}")
        print(f"Использованный промпт: {out['system_prompt_used'][:80]}...")
        print(f"Ответ: {out['response']}")

        results.append({
            "text_id": idx,
            "source_text": text,
            "expected_category": expected_category,
            "category": out["category"],
            "intent": out["intent"],
            "response": out["response"],
            "category_matched": out["category"] == expected_category,
        })

    # Сводка: совпадение категорий и распределение
    matched = sum(1 for r in results if r["category_matched"])
    print(f"\n===== Итог =====")
    print(f"Категория определена верно: {matched}/{len(results)}")

    from collections import Counter
    dist = Counter(r["category"] for r in results)
    print("Распределение:", dict(dist))

    # Сохранение
    output = Path("day04_results.json")
    output.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Результаты сохранены в {output.resolve()}")


if __name__ == "__main__":
    main()