from __future__ import annotations

import os
import platform
from pathlib import Path

from .base import PlatformAdapter


def _read_os_release() -> dict:
    """Прочитать /etc/os-release (или /usr/lib/os-release) без внешних команд."""
    for candidate in ("/etc/os-release", "/usr/lib/os-release"):
        try:
            data = {}
            with open(candidate, "r", encoding="utf-8") as source:
                for line in source:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    data[key] = value.strip().strip('"').strip("'")
            if data:
                return data
        except OSError:
            continue
    return {}


class LinuxAdapter(PlatformAdapter):
    """Всё, что агент должен знать именно про Linux."""

    def describe_os(self) -> dict:
        info = _read_os_release()
        distro = info.get("PRETTY_NAME") or " ".join(
            part for part in (info.get("NAME"), info.get("VERSION")) if part
        )
        kernel = platform.release()
        if distro:
            version = f"{distro} (ядро {kernel})" if kernel else distro
        else:
            # Резервный вариант: дистрибутив не определён — отдаём версию ядра.
            version = f"Linux, ядро {kernel}" if kernel else None
        return {
            "os_family": "Linux",
            "os_version": version,
            "architecture": platform.machine() or None,  # 'x86_64' / 'aarch64'
        }

    def get_user_data_directory(self) -> Path:
        # Спецификация XDG: путь из XDG_DATA_HOME должен быть абсолютным,
        # иначе его следует игнорировать. По умолчанию ~/.local/share.
        xdg = os.environ.get("XDG_DATA_HOME", "")
        root = Path(xdg) if xdg and os.path.isabs(xdg) else Path.home() / ".local" / "share"
        return root / "ReadinessAgent"

    def required_command(self) -> str:
        return "sh"
