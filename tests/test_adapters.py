import unittest
from pathlib import Path

from app.platforms.base import PlatformAdapter
from app.platforms.windows import WindowsAdapter
from app.platforms.linux import LinuxAdapter
from app.platforms.factory import get_adapter


class PlatformTests(unittest.TestCase):
    def test_factory_returns_adapters(self):
        self.assertIsInstance(get_adapter("Windows"), WindowsAdapter)
        self.assertIsInstance(get_adapter("Linux"), LinuxAdapter)

    def test_factory_rejects_unsupported_os(self):
        with self.assertRaises((ValueError, RuntimeError)):
            get_adapter("ImaginaryOS")

    def test_adapters_follow_contract(self):
        for adapter in (get_adapter("Windows"), get_adapter("Linux")):
            self.assertIsInstance(adapter, PlatformAdapter)
            self.assertIsInstance(adapter.get_user_data_directory(), Path)
            self.assertTrue(adapter.required_command())
            self.assertEqual(adapter.describe_os()["os_family"] in ("Windows", "Linux"), True)


if __name__ == "__main__":
    unittest.main()
