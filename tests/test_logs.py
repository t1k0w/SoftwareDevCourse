import json
import logging

import pytest

from tictactoe import __version__
from tictactoe.config import Settings
from tictactoe.logs import log_event, setup_logging


@pytest.fixture
def log_file(tmp_path):
    path = tmp_path / "test.log"
    logger = setup_logging(Settings(log_level="DEBUG", log_file=str(path)))
    yield path
    for handler in logger.handlers:
        handler.close()
    logger.handlers = []


def read_events(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_event_is_one_json_line(log_file):
    logger = logging.getLogger("tictactoe")
    log_event(logger, logging.INFO, "game_finished", game_id="abc", winner="X", moves=5)
    [event] = read_events(log_file)
    assert event["event"] == "game_finished"
    assert event["level"] == "info"
    assert event["service"] == "tictactoe"
    assert event["version"] == __version__
    assert event["game_id"] == "abc"
    assert event["moves"] == 5


def test_time_is_utc_with_milliseconds(log_file):
    log_event(logging.getLogger("tictactoe"), logging.INFO, "app_started")
    [event] = read_events(log_file)
    # 2026-12-07T18:41:18.417Z
    assert event["ts"].endswith("Z")
    assert len(event["ts"]) == len("2026-12-07T18:41:18.417Z")


def test_level_filter(tmp_path):
    path = tmp_path / "quiet.log"
    logger = setup_logging(Settings(log_level="WARNING", log_file=str(path)))
    log_event(logger, logging.INFO, "not_written")
    log_event(logger, logging.ERROR, "written")
    for handler in logger.handlers:
        handler.close()
    assert [e["event"] for e in read_events(path)] == ["written"]


def test_exception_is_logged(log_file):
    logger = logging.getLogger("tictactoe")
    try:
        raise RuntimeError("boom")
    except RuntimeError:
        logger.critical("app_crashed", exc_info=True)
    [event] = read_events(log_file)
    assert event["level"] == "critical"
    assert "RuntimeError: boom" in event["error"]
