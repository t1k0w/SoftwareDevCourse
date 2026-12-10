import json
import sqlite3

import pytest

from tictactoe import cli


@pytest.fixture
def env(tmp_path, monkeypatch):
    """Каждый тест пишет базу и лог во временную папку."""
    monkeypatch.setenv("TICTACTOE_DB", str(tmp_path / "games.db"))
    monkeypatch.setenv("TICTACTOE_LOG_FILE", str(tmp_path / "game.log"))
    monkeypatch.setenv("TICTACTOE_LOG_LEVEL", "DEBUG")
    yield tmp_path
    for handler in cli.log.handlers:
        handler.close()
    cli.log.handlers = []


def feed(monkeypatch, answers):
    """Подменяет input(): ответы берутся по очереди из списка."""
    answers = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))


def events(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


# вдвоём, X ставит 1, 2, 3 и выигрывает, потом отказ от новой партии
X_WINS = ["n", "1", "4", "2", "5", "3", "n"]


def test_two_players_game_is_logged(env, monkeypatch, capsys):
    feed(monkeypatch, X_WINS)
    cli.main([])
    assert "Победили крестики!" in capsys.readouterr().out

    logged = events(env / "game.log")
    names = [e["event"] for e in logged]
    assert names[0] == "app_started"
    assert names.count("move") == 5
    assert names[-3:] == ["game_finished", "game_saved", "app_stopped"]

    finished = logged[-3]
    assert finished["winner"] == "X"
    assert finished["moves"] == 5
    # все события партии связаны одним game_id
    game_ids = {e["game_id"] for e in logged if "game_id" in e}
    assert len(game_ids) == 1


def test_finished_game_is_saved(env, monkeypatch):
    feed(monkeypatch, X_WINS)
    cli.main([])
    db = sqlite3.connect(env / "games.db")
    rows = db.execute("SELECT mode, winner, moves FROM games").fetchall()
    db.close()
    assert rows == [("pvp", "X", 5)]


def test_stats(env, monkeypatch, capsys):
    cli.main(["--stats"])
    assert "партий пока нет" in capsys.readouterr().out

    feed(monkeypatch, X_WINS)
    cli.main([])
    capsys.readouterr()
    cli.main(["--stats"])
    out = capsys.readouterr().out
    assert "Всего партий: 1" in out
    assert "победы X: 1" in out


def test_bad_config_stops_startup(monkeypatch, capsys):
    monkeypatch.setenv("TICTACTOE_LOG_LEVEL", "LOUD")
    with pytest.raises(SystemExit) as stop:
        cli.main([])
    assert stop.value.code == 2
    assert "TICTACTOE_LOG_LEVEL" in capsys.readouterr().err


def test_broken_database_stops_startup(env, capsys):
    (env / "games.db").write_text("это не база sqlite")
    with pytest.raises(SystemExit) as stop:
        cli.main(["--stats"])
    assert stop.value.code == 1
    assert "Не удалось открыть базу" in capsys.readouterr().err
    assert events(env / "game.log")[-1]["event"] == "database_unavailable"
