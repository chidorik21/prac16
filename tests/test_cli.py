import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "main.py"


def run_main(*args, cwd=None):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, str(MAIN), *args], cwd=cwd, env=env,
                          capture_output=True, text=True, encoding="utf-8")


def load(out, name="summary.json"):
    return json.loads((Path(out) / name).read_text(encoding="utf-8"))


class CliTests(unittest.TestCase):
    def scenario(self, name):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as other_cwd:
            proc = run_main("--scenario", str(ROOT / "scenarios" / name), "--output-dir", out, cwd=other_cwd)
            data = load(out)
            text = (Path(out) / "summary.txt").read_text(encoding="utf-8")
        return proc.returncode, data, text

    def test_low_disk_is_not_ready(self):
        code, data, text = self.scenario("low_disk.json")
        self.assertEqual((code, data["conclusion"], data["mode"]), (2, "NOT_READY", "SIMULATION"))
        self.assertIn("NOT_READY", text)

    def test_missing_command_is_not_ready(self):
        code, data, _ = self.scenario("missing_command.json")
        self.assertEqual((code, data["conclusion"]), (2, "NOT_READY"))

    def test_unknown_disk_is_undetermined(self):
        code, data, text = self.scenario("unknown_disk.json")
        self.assertEqual((code, data["conclusion"], data["mode"]), (3, "UNDETERMINED", "SIMULATION"))
        self.assertIn("UNDETERMINED", text)

    def test_borderline_threshold_change(self):
        _, data, _ = self.scenario("borderline_disk.json")
        self.assertEqual(next(c for c in data["checks"] if c["id"] == "disk_space")["status"], "PASS")
        profile = json.loads((ROOT / "profiles" / "requirements.json").read_text(encoding="utf-8"))
        profile["minimum_free_disk_mb"] = 400
        with tempfile.TemporaryDirectory() as tmp:
            prof = Path(tmp) / "p.json"
            prof.write_text(json.dumps(profile), encoding="utf-8")
            proc = run_main("--profile", str(prof), "--scenario", str(ROOT / "scenarios" / "borderline_disk.json"),
                            "--output-dir", str(Path(tmp) / "out"))
            data = load(Path(tmp) / "out")
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(next(c for c in data["checks"] if c["id"] == "disk_space")["status"], "FAIL")

    def test_real_mode_and_consistent_conclusion(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as other_cwd:
            proc = run_main("--output-dir", out, cwd=other_cwd)  # запуск по абсолютному пути из другого каталога
            data = load(out)
            text = (Path(out) / "summary.txt").read_text(encoding="utf-8")
        self.assertEqual(data["mode"], "REAL")
        self.assertEqual(len(data["checks"]), 6)
        self.assertIn(proc.returncode, (0, 2, 3))
        self.assertIn(f"ИТОГОВОЕ ЗАКЛЮЧЕНИЕ: {data['conclusion']}", text)
        self.assertIn(data["conclusion"], proc.stdout)

    def test_bad_profile_is_technical_error(self):
        proc = run_main("--profile", "no_such_profile.json")
        self.assertEqual(proc.returncode, 1)


if __name__ == "__main__":
    unittest.main()
