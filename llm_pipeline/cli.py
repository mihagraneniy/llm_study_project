"""Командная строка mini-product: текст на входе — анализ, категория, structured JSON и ответ на выходе.

Примеры:
  python -m llm_pipeline "Списали деньги дважды, верните средства"
  python -m llm_pipeline -f examples/01_complaint.txt
  python -m llm_pipeline -f examples --save outputs/day07_results.json
  python -m llm_pipeline - < письмо.txt               # stdin (в PowerShell 5.1 используйте -f)
  python -m llm_pipeline --offline -f examples      # без ключа: проверка установки
"""
import argparse
import json
import sys
from pathlib import Path

from llm_pipeline.chain import ChainResult, run_chain
from llm_pipeline.logging_config import setup_logging
from llm_pipeline.report import format_result

OFFLINE_BANNER = (
    "ОФЛАЙН-РЕЖИМ: запросы к GigaChat не выполняются, ответы модели подставные. "
    "Режим нужен только для проверки установки."
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m llm_pipeline",
        description="Анализ обращения: смысл, категория, structured JSON и итоговый ответ.",
        epilog="Код выхода: 0 — все обращения обработаны (ok/degraded), 1 — хотя бы одно failed, 2 — ошибка аргументов.",
    )
    parser.add_argument("text", nargs="?", help="текст обращения; «-» — прочитать из stdin")
    parser.add_argument(
        "-f", "--file", action="append", default=[], metavar="PATH",
        help="файл .txt или папка с файлами .txt; можно указать несколько раз",
    )
    parser.add_argument("--json", action="store_true", help="печатать результат в JSON вместо текста")
    parser.add_argument("--save", metavar="PATH", help="сохранить все результаты в JSON-файл")
    parser.add_argument("--verbose", action="store_true", help="подробный лог каждого шага")
    parser.add_argument("--offline", action="store_true", help="без API, с подставными ответами модели")
    return parser


def collect_inputs(text: str | None, files: list[str]) -> list[tuple[str, str]]:
    """Возвращает список (источник, текст). Бросает ValueError при неверных путях."""
    inputs: list[tuple[str, str]] = []
    if text == "-":
        inputs.append(("stdin", sys.stdin.read()))
    elif text is not None:
        inputs.append(("argument", text))

    for raw_path in files:
        path = Path(raw_path)
        if path.is_dir():
            paths = sorted(path.glob("*.txt"))
            if not paths:
                raise ValueError(f"В папке {path} нет файлов .txt")
        elif path.is_file():
            paths = [path]
        else:
            raise ValueError(f"Файл или папка не найдены: {path}")
        inputs.extend((str(p), p.read_text(encoding="utf-8")) for p in paths)
    return inputs


def enable_offline_mode() -> None:
    """Подменяет HTTP-запрос к модели поддельным (тот же механизм, что в тестах)."""
    from llm_pipeline import client
    from llm_pipeline.fakes import FakeAPI

    client._call_api = FakeAPI()
    client.RETRY_BASE_DELAY = 0.0


def to_record(source: str, result: ChainResult) -> dict:
    return {"source": source, **result.model_dump()}


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # Не падать на символах, которых нет в кодировке консоли (например, ₽ в cp1251).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    setup_logging(args.verbose)

    try:
        inputs = collect_inputs(args.text, args.file)
    except ValueError as exc:
        parser.error(str(exc))
    if not inputs:
        parser.error("укажите текст, «-» для stdin или --file")

    if args.offline:
        enable_offline_mode()
        print(OFFLINE_BANNER, file=sys.stderr)

    records = []
    for idx, (source, text) in enumerate(inputs, 1):
        result = run_chain(text)
        records.append(to_record(source, result))
        if not args.json:
            if len(inputs) > 1:
                print(f"\n===== {idx}/{len(inputs)}: {source} =====")
            print(format_result(result))

    if args.json:
        payload = records[0] if len(records) == 1 else records
        print(json.dumps(payload, ensure_ascii=False, indent=2))

    if args.save:
        path = Path(args.save)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Результаты сохранены в {path}", file=sys.stderr)

    if len(records) > 1 and not args.json:
        statuses = {s: sum(r["status"] == s for r in records) for s in ("ok", "degraded", "failed")}
        print(f"\nИтого: {len(records)}, " + ", ".join(f"{k}: {v}" for k, v in statuses.items()))

    return 1 if any(r["status"] == "failed" for r in records) else 0
