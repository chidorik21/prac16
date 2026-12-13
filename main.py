"""Точка входа. Основную функциональность реализуют модули app/."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from app.platforms.factory import get_adapter
from app.probe import collect_observations
from app.evaluator import evaluate_checks, aggregate_conclusion
from app.reporting import save_reports

ROOT = Path(__file__).resolve().parent
ALLOWED_OVERRIDE_FIELDS = {"free_disk_mb", "data_dir_writable", "command_present", "python_version"}
EXIT_CODES = {"READY": 0, "NOT_READY": 2, "UNDETERMINED": 3}


def project_path(value: str) -> Path:
   """Путь к профилю/сценарию относительно проекта, если он не абсолютный."""
   path = Path(value)
   return path if path.is_absolute() else ROOT / path


def load_json(path: Path) -> dict:
   with path.open("r", encoding="utf-8") as source:
       data = json.load(source)
   if not isinstance(data, dict):
       raise ValueError(f"Ожидался JSON-объект: {path}")
   return data


def apply_scenario(observations: dict, scenario: dict) -> dict:
   overrides = scenario.get("overrides")
   if not isinstance(overrides, dict):
       raise ValueError("В сценарии требуется объект 'overrides'")
   unexpected = set(overrides) - ALLOWED_OVERRIDE_FIELDS
   if unexpected:
       raise ValueError(f"Недопустимые поля сценария: {', '.join(sorted(unexpected))}")
   result = dict(observations)
   result.update(overrides)
   return result


def run(argv: list[str] | None = None) -> int:
   parser = argparse.ArgumentParser(description="Агент проверки готовности рабочего места")
   parser.add_argument("--profile", default="profiles/requirements.json", help="JSON-профиль относительно проекта")
   parser.add_argument("--scenario", help="JSON-сценарий отрицательной проверки (не заменяет проверку на другой ОС)")
   parser.add_argument("--output-dir", type=Path, help="Каталог результатов; относительный путь зависит от текущего каталога")
   args = parser.parse_args(argv)

   try:
       profile = load_json(project_path(args.profile))
       adapter = get_adapter()
       metadata = adapter.describe_os()
       observations = collect_observations(adapter)
       observations.update(metadata)
       scenario_name = None
       overridden: list[str] = []
       if args.scenario:
           scenario = load_json(project_path(args.scenario))
           scenario_name = str(scenario.get("name", "Без названия"))
           observations = apply_scenario(observations, scenario)
           overridden = sorted(scenario["overrides"])

       checks = evaluate_checks(observations, profile)
       conclusion = aggregate_conclusion(checks)
       report = {
           "product": "Агент проверки готовности рабочего места",
           "profile": str(profile.get("name", "Без названия")),
           "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "mode": "SIMULATION" if args.scenario else "REAL",
           "scenario": scenario_name,
           "overridden_fields": overridden,
           "environment": observations,
           "checks": checks,
           "conclusion": conclusion,
       }
       output_dir = args.output_dir if args.output_dir is not None else ROOT / "reports"
       json_path, text_path = save_reports(report, output_dir)
       print(f"Заключение: {conclusion}")
       print(f"JSON: {json_path}")
       print(f"Текст: {text_path}")
       return EXIT_CODES[conclusion]
   except (OSError, ValueError, TypeError, RuntimeError, KeyError) as error:
       print(f"Ошибка выполнения: {error}", file=sys.stderr)
       return 1


if __name__ == "__main__":
   raise SystemExit(run())
