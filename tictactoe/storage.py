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


# Колонки во всех запросах перечислены явно, без SELECT *. Если в таблицу
# добавят новые колонки, эти запросы продолжат работать как раньше.

def save_game(conn, mode, winner, moves, duration_ms=None, played_at=None):
    """Сохраняет законченную партию. winner - X, O или None при ничьей."""
    conn.execute(
        "INSERT INTO games (played_at, mode, winner, moves, duration_ms) VALUES (?, ?, ?, ?, ?)",
        (played_at or utc_now(), mode, winner, moves, duration_ms),
    )


def stats(conn):
    """Сколько партий выиграли X, O и сколько закончились вничью."""
    totals = {"X": 0, "O": 0, "draw": 0}
    rows = conn.execute(
        "SELECT COALESCE(winner, 'draw') AS outcome, COUNT(*) FROM games GROUP BY outcome"
    )
    for outcome, count in rows:
        totals[outcome] = count
    return totals


def average_duration_ms(conn):
    """Средняя длительность партии или None, если её не у кого посчитать.

    AVG пропускает NULL, поэтому партии, сохранённые до миграции 002,
    на результат не влияют.
    """
    (value,) = conn.execute("SELECT AVG(duration_ms) FROM games").fetchone()
    return None if value is None else round(value)


def recent_games(conn, limit=10):
    """Последние партии, новые сначала: (played_at, mode, winner, moves, duration_ms)."""
    return conn.execute(
        "SELECT played_at, mode, winner, moves, duration_ms FROM games ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
