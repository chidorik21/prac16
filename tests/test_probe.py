import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.platforms.base import PlatformAdapter
from app import probe


class FakeAdapter(PlatformAdapter):
    def __init__(self, directory):
        self.directory = Path(directory)

    def describe_os(self):
        return {"os_family": "Linux", "os_version": "t", "architecture": "x86_64"}

    def get_user_data_directory(self):
        return self.directory

    def required_command(self):
        return "definitely-no-such-command-xyz"


class ProbeTests(unittest.TestCase):
    def test_collects_required_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            obs = probe.collect_observations(FakeAdapter(Path(tmp) / "agent"))
            for key in ("python_version", "free_disk_mb", "data_dir_writable",
                        "data_directory", "required_command", "command_present"):
                self.assertIn(key, obs)
            self.assertIs(obs["data_dir_writable"], True)
            self.assertIs(obs["command_present"], False)  # команды нет -> False, не None и не True
            self.assertFalse((Path(tmp) / "agent").exists(), "каталог данных не должен создаваться")
            self.assertEqual(os.listdir(tmp), [], "временный файл должен быть удалён")

    def test_exception_never_gives_true(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch("app.probe.tempfile.mkstemp", side_effect=ValueError("boom")):
                self.assertIsNone(probe.check_directory_writable(Path(tmp)))
            with mock.patch("app.probe.tempfile.mkstemp", side_effect=PermissionError("no")):
                self.assertIs(probe.check_directory_writable(Path(tmp)), False)

    def test_disk_error_gives_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch("app.probe.shutil.disk_usage", side_effect=OSError("io")):
                obs = probe.collect_observations(FakeAdapter(tmp))
            self.assertIsNone(obs["free_disk_mb"])
            self.assertIn("free_disk_mb", obs["diagnostics"])


if __name__ == "__main__":
    unittest.main()
