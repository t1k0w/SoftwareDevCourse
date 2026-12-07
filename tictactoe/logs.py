"""Структурированные логи: каждое событие - одна строка JSON.

Пример строки:
{"ts": "2026-12-07T18:41:18.417Z", "level": "info", "service": "tictactoe",
 "version": "0.2.0", "event": "game_finished", "game_id": "4f0c1a9b2d3e",
 "winner": "X", "moves": 7, "duration_ms": 18250}

Поля стабильные, поэтому лог можно фильтровать и считать программой,
например: grep '"event": "game_finished"' tictactoe.log
game_id связывает все события одной партии.

Логи пишутся в файл, а не на экран, чтобы не мешать игре. Файл ротируется:
когда он дорастает до TICTACTOE_LOG_MAX_KB, старый переименовывается в
.1, .2 и так далее, лишние удаляются. Так лог не займёт весь диск.
"""

import json
import logging
import logging.handlers
from datetime import datetime, timezone

from . import __version__

SERVICE = "tictactoe"
LOGGER_NAME = "tictactoe"


class JsonFormatter(logging.Formatter):
    def format(self, record):
        data = {
            # время всегда в UTC с миллисекундами
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "level": record.levelname.lower(),
            "service": SERVICE,
            "version": __version__,
            "event": record.getMessage(),
        }
        data.update(getattr(record, "fields", {}))
        if record.exc_info:
            data["error"] = self.formatException(record.exc_info)
        return json.dumps(data, ensure_ascii=False)


def setup_logging(settings):
    """Настраивает логгер игры по настройкам из config.Settings."""
    logger = logging.getLogger(LOGGER_NAME)
    for old in logger.handlers:
        old.close()
    handler = logging.handlers.RotatingFileHandler(
        settings.log_file,
        maxBytes=settings.log_max_kb * 1024,
        backupCount=settings.log_backups,
        encoding="utf-8",
    )
    handler.setFormatter(JsonFormatter())
    logger.handlers = [handler]
    logger.setLevel(settings.log_level)
    logger.propagate = False
    return logger


def log_event(logger, level, event, **fields):
    """Записывает событие event с дополнительными полями."""
    logger.log(level, event, extra={"fields": fields})
