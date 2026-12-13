from __future__ import annotations

import os
import platform
from pathlib import Path

from .base import PlatformAdapter


class WindowsAdapter(PlatformAdapter):
    """Всё, что агент должен знать именно про Windows."""

    def describe_os(self) -> dict:
        # platform.version() в Windows выглядит как '10.0.22631'; номер сборки
        # >= 22000 означает Windows 11 (ядро у неё по-прежнему 10.0).
        full = platform.version() or ""
        build = None
        parts = full.split(".")
        if len(parts) >= 3 and parts[0] == "10" and parts[2].isdigit():
            build = int(parts[2])
        release = platform.release() or ""  # '10' или '11' на новых Python
        if build is not None:
            release = "11" if build >= 22000 else "10"
        version = f"{release} (сборка {full})" if release and full else (full or release or None)
        return {
            "os_family": "Windows",
            "os_version": version,
            "architecture": platform.machine() or None,  # 'AMD64' / 'ARM64'
        }

    def get_user_data_directory(self) -> Path:
        # %LOCALAPPDATA% — штатное место пользовательских данных, права
        # администратора не нужны. Запасной вариант — стандартная структура профиля.
        base = os.environ.get("LOCALAPPDATA")
        root = Path(base) if base else Path.home() / "AppData" / "Local"
        return root / "ReadinessAgent"

    def required_command(self) -> str:
        return "cmd.exe"
