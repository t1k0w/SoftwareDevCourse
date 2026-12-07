import pytest

from tictactoe.migrate import migrate
from tictactoe.storage import average_duration_ms, connect, recent_games, save_game, stats


@pytest.fixture
def conn(tmp_path):
    """База со всеми миграциями проекта."""
    connection = connect(str(tmp_path / "games.db"))
    migrate(connection)
    yield connection
    connection.close()


def test_empty_stats(conn):
    assert stats(conn) == {"X": 0, "O": 0, "draw": 0}


def test_stats_count_wins_and_draws(conn):
    save_game(conn, "bot_hard", "X", 7)
    save_game(conn, "bot_hard", "X", 5)
    save_game(conn, "pvp", "O", 6)
    save_game(conn, "bot_easy", None, 9)
    assert stats(conn) == {"X": 2, "O": 1, "draw": 1}


def test_recent_games_newest_first(conn):
    save_game(conn, "pvp", "X", 5, 15000, played_at="2026-12-07T10:00:00+00:00")
    save_game(conn, "bot_easy", None, 9, 30000, played_at="2026-12-07T11:00:00+00:00")
    assert recent_games(conn) == [
        ("2026-12-07T11:00:00+00:00", "bot_easy", "draw", 9, 30000),
        ("2026-12-07T10:00:00+00:00", "pvp", "X", 5, 15000),
    ]


def test_recent_games_limit(conn):
    for _ in range(5):
        save_game(conn, "pvp", "X", 5)
    assert len(recent_games(conn, limit=3)) == 3


def test_average_duration(conn):
    assert average_duration_ms(conn) is None
    save_game(conn, "pvp", "X", 5, 1000)
    save_game(conn, "pvp", "O", 6, 2001)
    assert average_duration_ms(conn) == 1500


def test_games_without_duration_are_skipped_in_average(conn):
    save_game(conn, "pvp", "X", 5)
    save_game(conn, "pvp", "X", 5, 4000)
    assert average_duration_ms(conn) == 4000


def test_both_result_columns_are_written(conn):
    save_game(conn, "pvp", "O", 6)
    save_game(conn, "pvp", None, 9)
    rows = conn.execute("SELECT winner, result FROM games ORDER BY id").fetchall()
    assert rows == [("O", "O"), (None, "draw")]
