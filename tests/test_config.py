import pytest

from tictactoe.config import ConfigError, Settings


def test_defaults_when_env_is_empty():
    settings = Settings.from_env({})
    assert settings == Settings()
    assert settings.log_level == "INFO"


def test_values_from_env(tmp_path):
    log_file = tmp_path / "game.log"
    settings = Settings.from_env({
        "TICTACTOE_LOG_LEVEL": "debug",
        "TICTACTOE_LOG_FILE": str(log_file),
        "TICTACTOE_LOG_MAX_KB": "64",
        "TICTACTOE_LOG_BACKUPS": "0",
    })
    assert settings.log_level == "DEBUG"
    assert settings.log_file == str(log_file)
    assert settings.log_max_kb == 64
    assert settings.log_backups == 0


def test_blank_value_means_default():
    assert Settings.from_env({"TICTACTOE_LOG_LEVEL": "  "}).log_level == "INFO"


def test_unknown_log_level():
    with pytest.raises(ConfigError, match="TICTACTOE_LOG_LEVEL"):
        Settings.from_env({"TICTACTOE_LOG_LEVEL": "LOUD"})


@pytest.mark.parametrize("value", ["abc", "0", "-5", "100001"])
def test_bad_log_size(value):
    with pytest.raises(ConfigError, match="TICTACTOE_LOG_MAX_KB"):
        Settings.from_env({"TICTACTOE_LOG_MAX_KB": value})


def test_log_file_in_missing_folder(tmp_path):
    with pytest.raises(ConfigError, match="TICTACTOE_LOG_FILE"):
        Settings.from_env({"TICTACTOE_LOG_FILE": str(tmp_path / "nope" / "game.log")})


def test_all_errors_reported_together():
    with pytest.raises(ConfigError) as error:
        Settings.from_env({"TICTACTOE_LOG_LEVEL": "LOUD", "TICTACTOE_LOG_BACKUPS": "x"})
    message = str(error.value)
    assert "TICTACTOE_LOG_LEVEL" in message
    assert "TICTACTOE_LOG_BACKUPS" in message
