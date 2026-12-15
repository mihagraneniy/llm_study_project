# LLM Study Project

Учебный пайплайн обработки текста на GigaChat. Текст проходит через модель, ответ валидируется
Pydantic-схемой, обращения классифицируются, и по категории выбирается стиль ответа.

## Структура

```
llm_pipeline/            # пакет с логикой пайплайна
  config.py              # настройки из .env
  client.py              # вызов GigaChat (только API)
  parsing.py             # разбор JSON, LLMOutputError с понятным описанием
  schemas.py             # Pydantic-схемы ответов
  analyzer.py            # дни 1–3: анализ текста
  router.py              # день 4: классификация и routing
  prompts/
    analysis.py          # промпты дней 1–3, варианты для эксперимента
    routing.py           # промпты классификации и ответов по категориям
demos/                   # запускаемые демо по дням
data/                    # входные тексты для демо
outputs/                 # результаты запусков (примеры уже сохранены)
docs/                    # выводы по экспериментам
tests/                   # офлайн-тесты, без вызова API
```

## Установка

Нужен Python 3.10+.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

## API-ключ

```powershell
Copy-Item .env.example .env
```

Впишите в `.env` значение `GIGACHAT_CREDENTIALS` (Authorization key из личного кабинета GigaChat).
Остальные переменные необязательные. `GIGACHAT_VERIFY_SSL=1` включает проверку сертификатов,
если в системе установлен корневой сертификат Минцифры.

## Демо по дням

Все команды запускаются из корня проекта.

| День | Команда | Что показывает | Результат |
|---|---|---|---|
| 1 | `python -m demos.day01_basic` | summary, 3 ключевые мысли, короткий ответ | `outputs/day01_results.json` |
| 2 | `python -m demos.day02_prompt_experiment` | сравнение 3 вариантов system prompt | `outputs/day02_prompt_experiment.csv`, [вывод](docs/day02_prompt_comparison.md) |
| 3 | `python -m demos.day03_structured_output` | JSON-схема, отчёт по теме и тональности, обработка сломанных ответов | `outputs/day03_results.json` |
| 3 | `python -m demos.day03_structured_output --offline` | только разбор сломанных ответов, без API | — |
| 4 | `python -m demos.day04_routing` | категория + intent, разный промпт ответа на каждую категорию | `outputs/day04_results.json` |

## Тесты

Тесты не обращаются к API: проверяют валидацию, обработку плохого JSON и routing с подменённой моделью.

```powershell
python -m pytest
```

## Прогресс

- [x] День 1 — базовый pipeline
- [x] День 2 — архитектура промптов, сравнение вариантов
- [x] День 3 — structured output и валидация
- [x] День 4 — классификация и routing
- [ ] День 5 — multi-step chain
- [ ] День 6 — retry, fallback, logging
- [ ] День 7 — финализация
