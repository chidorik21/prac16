"""Платформонезависимые вспомогательные функции нормализации значений.

Здесь нет обращений к операционной системе: модуль только приводит
строки к единому виду, чтобы адаптеры и оценщик говорили на одном языке.
"""
from __future__ import annotations

import re

# Все известные написания архитектур -> два канонических обозначения профиля.
_ARCH_ALIASES = {
    "x86_64": "x86_64",
    "amd64": "x86_64",
    "x64": "x86_64",
    "x86-64": "x86_64",
    "arm64": "arm64",
    "aarch64": "arm64",
    "arm64ec": "arm64",
}


def normalize_architecture(value: str | None) -> str | None:
    """AMD64/x86_64 -> 'x86_64', ARM64/aarch64 -> 'arm64'.

    Незнакомое обозначение возвращается в нижнем регистре без изменений
    (оно не совпадёт с профилем и будет признано несоответствием).
    Пустое значение -> None (то есть «неизвестно»).
    """
    if value is None:
        return None
    text = str(value).strip().lower()
    if not text:
        return None
    return _ARCH_ALIASES.get(text, text)


def parse_version(value: str | None) -> tuple[int, ...] | None:
    """'3.10' -> (3, 10); '3.12.0rc1' -> (3, 12, 0). Не удалось -> None.

    Сравнивать нужно кортежи чисел: строка '3.9' > '3.10' лексикографически,
    а кортеж (3, 9) < (3, 10) — как и должно быть.
    """
    if value is None:
        return None
    parts = []
    for chunk in str(value).strip().split("."):
        match = re.match(r"\d+", chunk)
        if not match:
            break
        parts.append(int(match.group()))
        if match.end() != len(chunk):  # '0rc1' — число закончилось, дальше суффикс
            break
    return tuple(parts) if parts else None
