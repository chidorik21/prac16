from __future__ import annotations

import platform

from .base import PlatformAdapter
from .linux import LinuxAdapter
from .windows import WindowsAdapter

# Единственное место в программе, где проверяется семейство ОС.
_ADAPTERS = {
    "windows": WindowsAdapter,
    "linux": LinuxAdapter,
}


def get_adapter(system_name: str | None = None) -> PlatformAdapter:
    """Выбрать подходящий адаптер. При None определить текущую ОС."""
    name = system_name if system_name is not None else platform.system()
    adapter_class = _ADAPTERS.get(str(name).strip().lower())
    if adapter_class is None:
        supported = ", ".join(sorted(cls.__name__.replace("Adapter", "") for cls in _ADAPTERS.values()))
        raise RuntimeError(
            f"Неподдерживаемая операционная система: '{name or 'не определена'}'. "
            f"Поддерживаются: {supported}."
        )
    return adapter_class()
