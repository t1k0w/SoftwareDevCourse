import pytest

from tictactoe.migrate import migrate
from tictactoe.storage import connect, recent_games, save_game, stats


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
    save_game(conn, "pvp", "X", 5, played_at="2026-12-07T10:00:00+00:00")
    save_game(conn, "bot_easy", None, 9, played_at="2026-12-07T11:00:00+00:00")
    assert recent_games(conn) == [
        ("2026-12-07T11:00:00+00:00", "bot_easy", None, 9),
        ("2026-12-07T10:00:00+00:00", "pvp", "X", 5),
    ]


def test_recent_games_limit(conn):
    for _ in range(5):
        save_game(conn, "pvp", "X", 5)
    assert len(recent_games(conn, limit=3)) == 3
