import json

import pytest

from tictactoe import cli


@pytest.fixture
def env(tmp_path, monkeypatch):
    """Каждый тест пишет лог во временную папку."""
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


def test_two_players_game_is_logged(env, monkeypatch, capsys):
    # вдвоём, X ставит 1, 2, 3 и выигрывает, потом отказ от новой партии
    feed(monkeypatch, ["n", "1", "4", "2", "5", "3", "n"])
    cli.main()
    assert "Победили крестики!" in capsys.readouterr().out

    logged = events(env / "game.log")
    names = [e["event"] for e in logged]
    assert names[0] == "app_started"
    assert names[1] == "game_started"
    assert names.count("move") == 5
    assert names[-2:] == ["game_finished", "app_stopped"]

    finished = logged[-2]
    assert finished["winner"] == "X"
    assert finished["moves"] == 5
    # все события партии связаны одним game_id
    game_ids = {e["game_id"] for e in logged if "game_id" in e}
    assert len(game_ids) == 1


def test_bad_config_stops_startup(monkeypatch, capsys):
    monkeypatch.setenv("TICTACTOE_LOG_LEVEL", "LOUD")
    with pytest.raises(SystemExit) as stop:
        cli.main()
    assert stop.value.code == 2
    assert "TICTACTOE_LOG_LEVEL" in capsys.readouterr().err
