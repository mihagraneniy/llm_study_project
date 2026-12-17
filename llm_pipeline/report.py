"""Человекочитаемый вывод результата цепочки (CLI и демо)."""
from llm_pipeline.chain import ChainResult

INDENT = " " * 14


def format_result(result: ChainResult) -> str:
    """Показывает, как текст прошёл через шаги цепочки и чем всё закончилось."""
    lines: list[str] = []
    m, c, f, s = result.meaning, result.classification, result.structured_fields, result.self_check
    if m:
        lines.append(f"[1 extract]   тема: {m.main_topic}")
        lines.append(f"{INDENT}цель: {m.user_goal}; эмоция: {m.emotion}")
        lines.append(f"{INDENT}детали: {'; '.join(m.important_details) or '-'}")
    if c:
        lines.append(f"[2 classify]  {c.category} / {c.intent}")
        lines.append(f"{INDENT}почему: {c.reason}")
    if f:
        lines.append(f"[3 fields]    {f.sentiment}, срочность {f.urgency}: {f.summary}")
        lines.extend(f"{INDENT}- {point}" for point in f.key_points)
        lines.append(f"{INDENT}действия: {'; '.join(f.required_actions)}")
    lines.append(f"[4 answer]    {result.final_answer}")
    if s:
        verdict = "PASS" if s.passed else "FAIL"
        lines.append(f"[5 check]     {verdict} (перегенераций: {result.revisions}) — {s.comment}")
        lines.extend(f"{INDENT}противоречие: {item}" for item in s.contradictions)
        lines.extend(f"{INDENT}потеряно: {item}" for item in s.missing_details)
    lines.append(f"СТАТУС: {result.status}")
    lines.extend(f"  предупреждение: {item}" for item in result.warnings)
    lines.extend(f"  ошибка: {item}" for item in result.errors)
    total = sum(t.elapsed_sec for t in result.trace)
    lines.append(f"  шагов: {len(result.trace)}, время: {total:.1f} с")
    return "\n".join(lines)
