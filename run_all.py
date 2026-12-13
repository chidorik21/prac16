"""Собирает подтверждения для матрицы испытаний (табл. 4) на ТЕКУЩЕЙ ОС.

Запускать отдельно в Windows и в Linux:  py run_all.py  /  python3 run_all.py
Скрипт ничего не подделывает: он запускает реальные команды и записывает
их фактический вывод и код завершения в results/<ОС>_evidence.txt.
"""
from __future__ import annotations

import os
import platform
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABEL = platform.system().lower() or "unknown"          # windows / linux
RESULTS = ROOT / "results"
SCENARIOS = ["low_disk", "missing_command", "unknown_disk", "borderline_disk"]


def run(title: str, args: list[str], cwd: Path, log: list[str]) -> int:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run(args, cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8")
    shown = " ".join(["py" if LABEL == "windows" else "python3", *args[1:]])
    log += [f"### {title}", f"Каталог запуска: {cwd}", f"Команда: {shown}",
            f"Код завершения: {proc.returncode}", "--- stdout ---", proc.stdout.rstrip(),
            "--- stderr ---", proc.stderr.rstrip() or "(пусто)", ""]
    print(f"{title}: код {proc.returncode}")
    return proc.returncode


def main() -> int:
    RESULTS.mkdir(exist_ok=True)
    py, main_py = sys.executable, str(ROOT / "main.py")
    log = [f"Время (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
           f"ОС: {platform.system()} {platform.release()} | {platform.version()}",
           f"Архитектура: {platform.machine()}", f"Python: {platform.python_version()}", ""]

    run("1. Реальный запуск", [py, "main.py", "--output-dir", f"results/{LABEL}_real"], ROOT, log)
    for name in SCENARIOS:
        run(f"2. Сценарий {name} (SIMULATION)",
            [py, "main.py", "--scenario", f"scenarios/{name}.json", "--output-dir", f"results/{LABEL}_{name}"], ROOT, log)
    with tempfile.TemporaryDirectory() as other:
        run("3. Запуск из другого каталога по абсолютному пути",
            [py, main_py, "--output-dir", str(RESULTS / f"{LABEL}_other_cwd")], Path(other), log)
    run("4. Модульные тесты", [py, "-m", "unittest", "discover", "-s", "tests", "-v"], ROOT, log)

    evidence = RESULTS / f"{LABEL}_evidence.txt"
    evidence.write_text("\n".join(log) + "\n", encoding="utf-8")
    print(f"Журнал: {evidence}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
