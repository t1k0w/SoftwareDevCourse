"""Работа с базой SQLite, где хранятся результаты партий."""

import sqlite3
from datetime import datetime, timezone


def connect(path):
    """Открывает базу.

    isolation_level=None отключает неявные транзакции модуля sqlite3:
    транзакции открываются явно через BEGIN и закрываются COMMIT или
    ROLLBACK (так работают миграции).
    """
    return sqlite3.connect(path, isolation_level=None)


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
