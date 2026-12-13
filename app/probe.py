"""Сборщик наблюдений: получает ФАКТЫ о рабочем месте, ничего не оценивая.

Правила модуля:
* ничего не устанавливается и не меняется в системе (временный файл
  создаётся и всегда удаляется; каталог данных не создаётся);
* если значение измерить не удалось — это None, а не «успех» и не «провал»;
* про конкретную ОС модуль ничего не знает — всё платформенное
  приходит из адаптера.
"""
from __future__ import annotations

import errno
import os
import platform
import shutil
import tempfile
from pathlib import Path

from .platforms.base import PlatformAdapter

BYTES_IN_MB = 1024 * 1024
# Ошибки, которые однозначно означают «писать сюда нельзя» (это FAIL, а не UNKNOWN).
_DENIED_ERRNO = {errno.EACCES, errno.EPERM, errno.EROFS}
_PROBE_PAYLOAD = b"readiness-agent-probe"


def nearest_existing_directory(path: Path) -> Path | None:
    """Ближайший существующий каталог: сам path или его первый существующий предок.

    Каталог данных агента может ещё не существовать (агент не установлен).
    Создавать его только ради проверки нельзя, поэтому мерим там, где он
    был бы создан: свободное место и права определяются родительским каталогом.
    """
    current = path
    for _ in range(64):
        if current.is_dir():
            return current
        if current.exists():  # на этом месте лежит файл — каталог создать нельзя
            return None
        if current.parent == current:
            return None
        current = current.parent
    return None


def check_directory_writable(directory: Path) -> bool | None:
    """Создать -> прочитать -> удалить временный файл.

    True  — все три операции удались;
    False — система однозначно отказала в доступе (нет прав, только чтение);
    None  — результат определить не удалось (любая другая ошибка).
    Исключение никогда не превращается в True.
    """
    temp_name = None
    try:
        handle, temp_name = tempfile.mkstemp(prefix=".readiness_probe_", dir=str(directory))
        with os.fdopen(handle, "wb") as stream:
            stream.write(_PROBE_PAYLOAD)
        with open(temp_name, "rb") as stream:
            if stream.read() != _PROBE_PAYLOAD:
                return False  # записали одно, прочитали другое — каталог ненадёжен
        os.remove(temp_name)
        temp_name = None
        return True
    except PermissionError:
        return False
    except OSError as error:
        return False if error.errno in _DENIED_ERRNO else None
    except Exception:  # noqa: BLE001 — любая неожиданность = «неизвестно», не «успех»
        return None
    finally:
        if temp_name is not None:  # уборка, даже если что-то пошло не так
            try:
                os.remove(temp_name)
            except OSError:
                pass


def collect_observations(adapter: PlatformAdapter) -> dict:
    """Безопасно собрать реальные измерения. Ничего не устанавливать и не менять в системе."""
    diagnostics: dict[str, str] = {}

    # 1. Версия Python — берём у работающего интерпретатора.
    try:
        python_version = platform.python_version()
    except Exception as error:  # noqa: BLE001
        python_version = None
        diagnostics["python_version"] = f"не удалось определить: {error}"

    # 2. Каталог данных и команда — это знание адаптера.
    data_directory = None
    try:
        data_directory = adapter.get_user_data_directory()
    except Exception as error:  # noqa: BLE001
        diagnostics["data_directory"] = f"адаптер не вернул каталог: {error}"

    required_command = None
    try:
        required_command = adapter.required_command()
    except Exception as error:  # noqa: BLE001
        diagnostics["required_command"] = f"адаптер не вернул команду: {error}"

    # 3. Наличие команды — факт (shutil.which ищет по PATH), а не догадка по имени ОС.
    command_present = None
    if required_command:
        try:
            command_present = shutil.which(required_command) is not None
        except Exception as error:  # noqa: BLE001
            diagnostics["command_present"] = f"поиск команды не удался: {error}"

    # 4. Место на диске и право записи — в файловой системе каталога данных.
    free_disk_mb = None
    data_dir_writable = None
    checked_path = None
    if data_directory is not None:
        target = nearest_existing_directory(Path(data_directory))
        if target is None:
            data_dir_writable = False
            diagnostics["data_dir_writable"] = f"путь {data_directory} занят файлом или недоступен"
        else:
            checked_path = str(target)
            try:
                free_disk_mb = shutil.disk_usage(target).free // BYTES_IN_MB
            except Exception as error:  # noqa: BLE001
                diagnostics["free_disk_mb"] = f"не удалось измерить: {error}"
            data_dir_writable = check_directory_writable(target)
            if data_dir_writable is None:
                diagnostics["data_dir_writable"] = "не удалось выполнить проверку записи"

    return {
        "python_version": python_version,
        "free_disk_mb": free_disk_mb,
        "data_dir_writable": data_dir_writable,
        "data_directory": str(data_directory) if data_directory is not None else None,
        "data_dir_checked_path": checked_path,
        "required_command": required_command,
        "command_present": command_present,
        "diagnostics": diagnostics,
    }
