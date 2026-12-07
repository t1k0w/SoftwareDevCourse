"""Совместимость схемы между версиями.

Во время обновления старая версия программы может ещё работать с базой,
к которой новая уже применила свои миграции. Поэтому:
- новые миграции не должны ломать запросы старой версии;
- данные, сохранённые старой версией, должны читаться новой.

Старая версия здесь - это запросы из её кода, записанные в тесте.
"""

import shutil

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


# INSERT из версии 0.3.0 (только миграция 001)
INSERT_0_3_0 = "INSERT INTO games (played_at, mode, winner, moves) VALUES (?, ?, ?, ?)"


def test_0_3_0_still_saves_games_after_002(conn, tmp_path):
    migrate(conn, migrations_up_to(tmp_path, 2))
    conn.execute(INSERT_0_3_0, ("2026-12-07T10:00:00+00:00", "pvp", "X", 5))
    assert stats(conn)["X"] == 1


def test_games_saved_before_002_are_readable(conn, tmp_path):
    migrate(conn, migrations_up_to(tmp_path, 1))
    conn.execute(INSERT_0_3_0, ("2026-12-07T10:00:00+00:00", "pvp", None, 9))
    migrate(conn, migrations_up_to(tmp_path, 2))
    assert recent_games(conn) == [("2026-12-07T10:00:00+00:00", "pvp", None, 9, None)]
    assert average_duration_ms(conn) is None
