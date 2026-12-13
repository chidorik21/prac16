import json
import tempfile
from pathlib import Path
import unittest
from app.reporting import save_reports


class ReportingTests(unittest.TestCase):
    def test_reports_are_valid_utf8(self):
        result = {"product": "Агент проверки", "profile": "Учебный профиль", "generated_at_utc": "2026-01-01T10:00:00+00:00", "mode": "REAL", "scenario": None,
                  "environment": {"os_family": "Linux", "os_version": "Учебная система", "architecture": "arm64"},
                  "checks": [{"id": "os", "status": "PASS", "expected": "Windows/Linux", "actual": "Linux", "message": "Проверено"}],
                  "conclusion": "READY"}
        with tempfile.TemporaryDirectory() as tmp:
            j, t = save_reports(result, Path(tmp)/"вывод")
            self.assertEqual(json.loads(j.read_text(encoding="utf-8"))["conclusion"], "READY")
            self.assertIn("Агент проверки", t.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
