"""Отчётность: превращает готовый результат в файлы. Решений не принимает
и не знает, какая ОС используется — только записывает то, что получила."""
from __future__ import annotations

import json
from pathlib import Path

_CONCLUSION_NOTES = {
    "READY": "Все проверки пройдены. Заключение действует только в пределах проверенных критериев.",
    "NOT_READY": "Выявлено несоответствие требованиям: установка не рекомендуется.",
    "UNDETERMINED": "Несоответствий не найдено, но часть проверок выполнить не удалось: готовность не подтверждена.",
}


def _build_text(report: dict) -> str:
    env = report.get("environment") or {}
    checks = report.get("checks") or []
    mode = report.get("mode", "REAL")
    conclusion = report.get("conclusion", "UNDETERMINED")

    lines = [
        str(report.get("product", "Агент проверки готовности рабочего места")),
        "=" * 60,
        f"Профиль требований: {report.get('profile', '-')}",
        f"Время проверки (UTC): {report.get('generated_at_utc', '-')}",
        f"Режим: {mode}",
    ]
    if mode == "SIMULATION":
        lines.append(f"Сценарий: {report.get('scenario') or '-'}")
        fields = report.get("overridden_fields")
        if fields:
            lines.append(f"Подменены значения: {', '.join(fields)}")
        lines.append("ВНИМАНИЕ: часть измерений подменена сценарием; это не фактическое испытание ОС.")
    lines += [
        "",
        "Среда:",
        f"  ОС: {env.get('os_family', '-')}",
        f"  Версия ОС: {env.get('os_version', '-')}",
        f"  Архитектура: {env.get('architecture', '-')}",
        f"  Python: {env.get('python_version', '-')}",
        f"  Каталог данных: {env.get('data_directory', '-')}",
        "",
        "Результаты проверок:",
    ]
    for check in checks:
        lines.append(f"  [{check.get('status', '?')}] {check.get('id', '?')}")
        lines.append(f"      ожидалось: {check.get('expected', '-')}")
        lines.append(f"      фактически: {check.get('actual', '-')}")
        lines.append(f"      пояснение: {check.get('message', '-')}")
    problems = [c for c in checks if c.get("status") in ("FAIL", "UNKNOWN")]
    if problems:
        lines += ["", "Причины заключения:"]
        lines += [f"  - {c.get('id')}: {c.get('status')} — {c.get('message')}" for c in problems]
    lines += [
        "",
        "=" * 60,
        f"ИТОГОВОЕ ЗАКЛЮЧЕНИЕ: {conclusion}",
        _CONCLUSION_NOTES.get(conclusion, ""),
    ]
    return "\n".join(lines) + "\n"


def save_reports(report: dict, output_dir: Path) -> tuple[Path, Path]:
    """Записать summary.json и summary.txt в UTF-8; вернуть оба пути."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "summary.json"
    text_path = output_dir / "summary.txt"
    # Оба файла строятся из одного словаря, поэтому заключение в них совпадает.
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    text_path.write_text(_build_text(report), encoding="utf-8")
    return json_path, text_path
