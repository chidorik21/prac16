import unittest

from app.evaluator import evaluate_checks, aggregate_conclusion
from app.normalize import normalize_architecture, parse_version

PROFILE = {
    "supported_os": ["Windows", "Linux"],
    "supported_architectures": ["x86_64", "arm64"],
    "minimum_python": "3.10",
    "minimum_free_disk_mb": 300,
}
OBS = {
    "os_family": "Linux", "os_version": "x", "architecture": "x86_64",
    "python_version": "3.12.3", "free_disk_mb": 800, "data_dir_writable": True,
    "data_directory": "/tmp/x", "required_command": "sh", "command_present": True,
}


def status(result, check_id):
    return next(c for c in result if c["id"] == check_id)["status"]


class ExtraEvaluatorTests(unittest.TestCase):
    def test_unsupported_architecture_fails(self):
        result = evaluate_checks({**OBS, "architecture": "riscv64"}, PROFILE)
        self.assertEqual(status(result, "architecture"), "FAIL")
        self.assertEqual(aggregate_conclusion(result), "NOT_READY")

    def test_unknown_is_never_ready(self):
        for key in ("free_disk_mb", "data_dir_writable", "command_present", "architecture", "python_version"):
            result = evaluate_checks({**OBS, key: None}, PROFILE)
            self.assertEqual(aggregate_conclusion(result), "UNDETERMINED", key)

    def test_fail_has_priority_over_unknown(self):
        result = evaluate_checks({**OBS, "free_disk_mb": None, "command_present": False}, PROFILE)
        self.assertEqual(aggregate_conclusion(result), "NOT_READY")

    def test_python_version_numeric_comparison(self):
        self.assertEqual(status(evaluate_checks({**OBS, "python_version": "3.9.18"}, PROFILE), "python_version"), "FAIL")
        self.assertEqual(status(evaluate_checks({**OBS, "python_version": "3.10.0"}, PROFILE), "python_version"), "PASS")
        self.assertEqual(status(evaluate_checks({**OBS, "python_version": "3.12.0rc1"}, PROFILE), "python_version"), "PASS")

    def test_disk_threshold_boundary(self):
        self.assertEqual(status(evaluate_checks({**OBS, "free_disk_mb": 300}, PROFILE), "disk_space"), "PASS")
        self.assertEqual(status(evaluate_checks({**OBS, "free_disk_mb": 299}, PROFILE), "disk_space"), "FAIL")

    def test_borderline_350_with_raised_threshold(self):
        self.assertEqual(status(evaluate_checks({**OBS, "free_disk_mb": 350}, PROFILE), "disk_space"), "PASS")
        raised = {**PROFILE, "minimum_free_disk_mb": 400}
        result = evaluate_checks({**OBS, "free_disk_mb": 350}, raised)
        self.assertEqual(status(result, "disk_space"), "FAIL")
        others = [c["status"] for c in result if c["id"] != "disk_space"]
        self.assertTrue(all(s == "PASS" for s in others))

    def test_empty_checks_not_ready(self):
        self.assertEqual(aggregate_conclusion([]), "UNDETERMINED")

    def test_normalization(self):
        self.assertEqual(normalize_architecture("AMD64"), "x86_64")
        self.assertEqual(normalize_architecture("ARM64"), "arm64")
        self.assertEqual(normalize_architecture("aarch64"), "arm64")
        self.assertIsNone(normalize_architecture(""))
        self.assertEqual(parse_version("3.10"), (3, 10))
        self.assertIsNone(parse_version("abc"))


if __name__ == "__main__":
    unittest.main()
