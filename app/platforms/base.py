from abc import ABC, abstractmethod
from pathlib import Path


class PlatformAdapter(ABC):
    """Единый контракт платформозависимых операций."""

    @abstractmethod
    def describe_os(self) -> dict:
        """Вернуть os_family, os_version, architecture."""

    @abstractmethod
    def get_user_data_directory(self) -> Path:
        """Вернуть каталог пользовательских данных агента."""

    @abstractmethod
    def required_command(self) -> str:
        """Вернуть имя системной команды для проверки наличия."""
