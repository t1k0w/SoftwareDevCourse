"""Совместимость схемы между версиями.

Во время обновления старая версия программы может ещё работать с базой,
к которой новая уже применила свои миграции. Поэтому:
- новые миграции не должны ломать запросы старой версии;
- данные, сохранённые старой версией, должны читаться новой.

Старая версия здесь - это запросы из её кода, записанные в тесте.
Новый код со старой схемой работать не обязан: он сам применяет свои
миграции при запуске.
"""

import shutil
import sqlite3

import pytest

from tictactoe.migrate import MIGRATIONS_DIR, find_migrations, migrate
from tictactoe.storage import average_duration_ms, connect, recent_games, stats


def migrations_up_to(tmp_path, last):
    """Папка только с миграциями до номера last включительно."""
    folder = tmp_path / f"migrations_{last}"
    folder.mkdir()
    for version, path in find_migrations(MIGRATIONS_DIR):
        if int(version[:3]) <= last:
            shutil.copy(path, folder)
    return folder


@pytest.fixture
def conn(tmp_path):
    connection = connect(str(tmp_path / "games.db"))
    yield connection
    connection.close()


# Запросы из версии 0.3.0 (знает только миграцию 001)
INSERT_0_3_0 = "INSERT INTO games (played_at, mode, winner, moves) VALUES (?, ?, ?, ?)"
STATS_0_3_0 = "SELECT COALESCE(winner, 'draw') AS outcome, COUNT(*) FROM games GROUP BY outcome"


@pytest.mark.parametrize("last", [2, 3])
def test_0_3_0_works_with_newer_schema(conn, tmp_path, last):
    migrate(conn, migrations_up_to(tmp_path, last))
    conn.execute(INSERT_0_3_0, ("2026-12-07T10:00:00+00:00", "pvp", "X", 5))
    assert dict(conn.execute(STATS_0_3_0).fetchall()) == {"X": 1}


def test_games_saved_by_0_3_0_are_readable(conn, tmp_path):
    migrate(conn, migrations_up_to(tmp_path, 1))
    conn.execute(INSERT_0_3_0, ("2026-12-07T10:00:00+00:00", "pvp", None, 9))
    migrate(conn)
    assert recent_games(conn) == [("2026-12-07T10:00:00+00:00", "pvp", "draw", 9, None)]
    assert average_duration_ms(conn) is None


def test_003_fills_result_for_existing_games(conn, tmp_path):
    migrate(conn, migrations_up_to(tmp_path, 2))
    for winner in ("X", "O", None):
        conn.execute(INSERT_0_3_0, ("2026-12-07T10:00:00+00:00", "pvp", winner, 7))
    migrate(conn, migrations_up_to(tmp_path, 3))

    rows = conn.execute("SELECT winner, result FROM games ORDER BY id").fetchall()
    assert rows == [("X", "X"), ("O", "O"), (None, "draw")]
    # проверка качества данных после переливки: пустых result не осталось
    (empty,) = conn.execute("SELECT COUNT(*) FROM games WHERE result IS NULL").fetchone()
    assert empty == 0


def test_rows_from_0_3_0_after_003_are_counted(conn, tmp_path):
    # 0.3.0 ещё работает после обновления схемы и пишет только winner
    migrate(conn, migrations_up_to(tmp_path, 3))
    conn.execute(INSERT_0_3_0, ("2026-12-07T10:00:00+00:00", "pvp", "O", 6))
    conn.execute(INSERT_0_3_0, ("2026-12-07T10:05:00+00:00", "pvp", None, 9))
    assert stats(conn) == {"X": 0, "O": 1, "draw": 1}


def test_result_accepts_only_known_values(conn, tmp_path):
    migrate(conn, migrations_up_to(tmp_path, 3))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO games (played_at, mode, result, moves) VALUES (?, ?, ?, ?)",
            ("2026-12-07T10:00:00+00:00", "pvp", "nobody", 9),
        )
