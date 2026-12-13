import unittest
from app.evaluator import evaluate_checks, aggregate_conclusion

PROFILE = {
    "supported_os": ["Windows", "Linux"],
    "supported_architectures": ["x86_64", "arm64"],
    "minimum_python": "3.10",
    "minimum_free_disk_mb": 300,
}
OBS = {
    "os_family": "Windows",
    "os_version": "11",
    "architecture": "AMD64",
    "python_version": "3.11.3",
    "free_disk_mb": 800,
    "data_dir_writable": True,
    "data_directory": "C:/Temp",
    "required_command": "cmd.exe",
    "command_present": True,
}


class EvaluatorTests(unittest.TestCase):
    def test_all_requirements_met(self):
        result = evaluate_checks(dict(OBS), PROFILE)
        self.assertEqual(len(result), 6)
        self.assertTrue(all(c["status"] == "PASS" for c in result))
        self.assertEqual(aggregate_conclusion(result), "READY")

    def test_low_disk_causes_refusal(self):
        result = evaluate_checks({**OBS, "free_disk_mb": 5}, PROFILE)
        self.assertEqual(aggregate_conclusion(result), "NOT_READY")
        self.assertEqual(next(c for c in result if c["id"] == "disk_space")["status"], "FAIL")

    def test_missing_command_causes_refusal(self):
        result = evaluate_checks({**OBS, "command_present": False}, PROFILE)
        self.assertEqual(aggregate_conclusion(result), "NOT_READY")

    def test_unknown_measurement_does_not_pass(self):
        result = evaluate_checks({**OBS, "free_disk_mb": None}, PROFILE)
        self.assertEqual(aggregate_conclusion(result), "UNDETERMINED")
        self.assertEqual(next(c for c in result if c["id"] == "disk_space")["status"], "UNKNOWN")

    def test_arm64_is_not_rejected_automatically(self):
        result = evaluate_checks({**OBS, "architecture": "aarch64"}, PROFILE)
        self.assertEqual(aggregate_conclusion(result), "READY")


if __name__ == "__main__":
    unittest.main()
