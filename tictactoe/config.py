"""Настройки из переменных окружения.

Настройки читаются и проверяются один раз при старте. Если что-то задано
неправильно, игра не запускается и сообщает, какую переменную исправить,
а не падает посреди партии.

Список переменных с примерами лежит в .env.example.
"""

import os
import sys
from dataclasses import dataclass

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


class ConfigError(ValueError):
    """Переменная окружения задана неправильно."""


@dataclass(frozen=True)
class Settings:
    db_path: str = "tictactoe.db"
    log_level: str = "INFO"
    log_file: str = "tictactoe.log"
    log_max_kb: int = 1024
    log_backups: int = 3

    @classmethod
    def from_env(cls, env=None):
        """Собирает настройки из env (по умолчанию os.environ).

        Проверяет все переменные сразу и сообщает обо всех ошибках вместе.
        """
        env = os.environ if env is None else env
        errors = []
        values = {
            "db_path": _file_path(env, "TICTACTOE_DB", cls.db_path, errors),
            "log_level": _choice(env, "TICTACTOE_LOG_LEVEL", cls.log_level, LOG_LEVELS, errors),
            "log_file": _file_path(env, "TICTACTOE_LOG_FILE", cls.log_file, errors),
            "log_max_kb": _int(env, "TICTACTOE_LOG_MAX_KB", cls.log_max_kb, 1, 100_000, errors),
            "log_backups": _int(env, "TICTACTOE_LOG_BACKUPS", cls.log_backups, 0, 50, errors),
        }
        if errors:
            raise ConfigError("\n".join(errors))
        return cls(**values)

    def describe(self):
        """Настройки для записи в лог.

        Секретов здесь сейчас нет. Если они появятся (пароль, токен),
        в этот словарь их добавлять нельзя.
        """
        return {
            "db_path": self.db_path,
            "log_level": self.log_level,
            "log_file": self.log_file,
        }


def load_settings():
    """Настройки из окружения. При ошибке выходит с кодом 2 и понятным текстом."""
    try:
        return Settings.from_env()
    except ConfigError as error:
        print(f"Ошибка конфигурации:\n{error}", file=sys.stderr)
        raise SystemExit(2) from None


def _raw(env, name):
    value = env.get(name)
    if value is None or not value.strip():
        return None
    return value.strip()


def _choice(env, name, default, allowed, errors):
    raw = _raw(env, name)
    if raw is None:
        return default
    if raw.upper() not in allowed:
        errors.append(f"{name}: допустимые значения {', '.join(allowed)}, получено {raw!r}")
        return default
    return raw.upper()


def _int(env, name, default, low, high, errors):
    raw = _raw(env, name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        errors.append(f"{name}: нужно целое число, получено {raw!r}")
        return default
    if not low <= value <= high:
        errors.append(f"{name}: нужно число от {low} до {high}, получено {value}")
        return default
    return value


def _file_path(env, name, default, errors):
    raw = _raw(env, name)
    if raw is None:
        return default
    folder = os.path.dirname(os.path.abspath(raw))
    if not os.path.isdir(folder):
        errors.append(f"{name}: папки {folder} не существует")
        return default
    return raw
