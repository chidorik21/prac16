"""Оценщик: сравнивает ФАКТЫ (observations) с ТРЕБОВАНИЯМИ (profile).

Модуль ничего не измеряет и не знает, какая ОС используется: только
сравнение и правило итогового решения. Три статуса:
PASS    — требование выполнено;
FAIL    — установлено несоответствие;
UNKNOWN — измерить не удалось (None) — это НЕ успех.
"""
from __future__ import annotations

from numbers import Real

from .normalize import normalize_architecture, parse_version

PASS, FAIL, UNKNOWN = "PASS", "FAIL", "UNKNOWN"


def _check(check_id: str, status: str, expected: str, actual, message: str) -> dict:
    return {
        "id": check_id,
        "status": status,
        "expected": expected,
        "actual": "не определено" if actual is None else str(actual),
        "message": message,
    }


def _profile_value(profile: dict, key: str):
    if key not in profile:
        raise ValueError(f"В профиле требований отсутствует поле '{key}'")
    return profile[key]


def _diagnostic(observations: dict, key: str) -> str:
    """Причина неудачного измерения, если сборщик её записал."""
    diagnostics = observations.get("diagnostics")
    if isinstance(diagnostics, dict) and diagnostics.get(key):
        return f" Причина: {diagnostics[key]}."
    return ""


def _check_os(observations: dict, profile: dict) -> dict:
    allowed = list(_profile_value(profile, "supported_os"))
    expected = " или ".join(allowed)
    actual = observations.get("os_family")
    if not actual:
        return _check("os", UNKNOWN, expected, None, "Семейство ОС определить не удалось.")
    if str(actual).lower() in {str(item).lower() for item in allowed}:
        return _check("os", PASS, expected, actual, "Семейство ОС поддерживается.")
    return _check("os", FAIL, expected, actual, "Семейство ОС не входит в список поддерживаемых.")


def _check_architecture(observations: dict, profile: dict) -> dict:
    allowed = [normalize_architecture(item) for item in _profile_value(profile, "supported_architectures")]
    expected = " или ".join(str(item) for item in allowed)
    raw = observations.get("architecture")
    normalized = normalize_architecture(raw)
    if normalized is None:
        return _check("architecture", UNKNOWN, expected, None, "Архитектуру определить не удалось.")
    if normalized in allowed:
        return _check("architecture", PASS, expected, raw, f"Архитектура поддерживается (нормализована: {normalized}).")
    return _check("architecture", FAIL, expected, raw, f"Архитектура {normalized} не входит в список поддерживаемых.")


def _check_python(observations: dict, profile: dict) -> dict:
    raw_min = _profile_value(profile, "minimum_python")
    minimum = parse_version(raw_min)
    if minimum is None:
        raise ValueError(f"Некорректная минимальная версия Python в профиле: {raw_min!r}")
    expected = f"не ниже {raw_min}"
    raw = observations.get("python_version")
    actual = parse_version(raw)
    if actual is None:
        return _check("python_version", UNKNOWN, expected, raw,
                      "Версию Python определить или разобрать не удалось." + _diagnostic(observations, "python_version"))
    # Сравнение кортежей чисел: (3, 9) < (3, 10), в отличие от строк.
    if actual >= minimum:
        return _check("python_version", PASS, expected, raw, "Версия Python достаточна.")
    return _check("python_version", FAIL, expected, raw, "Версия Python ниже минимально допустимой.")


def _check_disk(observations: dict, profile: dict) -> dict:
    minimum = _profile_value(profile, "minimum_free_disk_mb")
    if isinstance(minimum, bool) or not isinstance(minimum, Real):
        raise ValueError(f"Некорректный порог свободного места в профиле: {minimum!r}")
    expected = f"не менее {minimum} МБ"
    free = observations.get("free_disk_mb")
    if free is None or isinstance(free, bool) or not isinstance(free, Real):
        return _check("disk_space", UNKNOWN, expected, None,
                      "Свободное место измерить не удалось." + _diagnostic(observations, "free_disk_mb"))
    if free >= minimum:
        return _check("disk_space", PASS, expected, f"{free} МБ", "Свободного места достаточно.")
    return _check("disk_space", FAIL, expected, f"{free} МБ", "Свободного места недостаточно.")


def _check_data_dir(observations: dict, profile: dict) -> dict:
    expected = "создание, чтение и удаление временного файла"
    writable = observations.get("data_dir_writable")
    where = observations.get("data_dir_checked_path") or observations.get("data_directory")
    suffix = f" Проверенный каталог: {where}." if where else ""
    if writable is True:
        return _check("data_dir_access", PASS, expected, "доступен", "Временный файл создан, прочитан и удалён." + suffix)
    if writable is False:
        return _check("data_dir_access", FAIL, expected, "недоступен", "Запись в каталог пользовательских данных невозможна." + suffix)
    return _check("data_dir_access", UNKNOWN, expected, None,
                  "Доступ к каталогу проверить не удалось." + _diagnostic(observations, "data_dir_writable") + suffix)


def _check_command(observations: dict, profile: dict) -> dict:
    command = observations.get("required_command")
    expected = f"наличие {command}" if command else "наличие системной команды"
    present = observations.get("command_present")
    if present is True:
        return _check("command", PASS, expected, "найдена", f"Команда {command} найдена в системе.")
    if present is False:
        return _check("command", FAIL, expected, "не найдена", f"Команда {command} отсутствует в системе.")
    return _check("command", UNKNOWN, expected, None,
                  "Наличие команды определить не удалось." + _diagnostic(observations, "command_present"))


def evaluate_checks(observations: dict, profile: dict) -> list[dict]:
    """Вернуть 6 проверок с id, status, expected, actual, message."""
    return [
        _check_os(observations, profile),
        _check_architecture(observations, profile),
        _check_python(observations, profile),
        _check_disk(observations, profile),
        _check_data_dir(observations, profile),
        _check_command(observations, profile),
    ]


def aggregate_conclusion(checks: list[dict]) -> str:
    """Приоритет: FAIL -> NOT_READY, затем UNKNOWN -> UNDETERMINED, иначе READY."""
    statuses = [check.get("status") for check in checks]
    if FAIL in statuses:
        return "NOT_READY"
    # Пустой список, UNKNOWN и любой незнакомый статус не дают права сказать READY.
    if not statuses or any(status != PASS for status in statuses):
        return "UNDETERMINED"
    return "READY"
