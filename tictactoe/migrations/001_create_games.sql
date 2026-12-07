-- 001: таблица с результатами сыгранных партий.
-- Добавлена в версии 0.3.0.

CREATE TABLE games (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    played_at TEXT    NOT NULL,  -- когда закончилась партия, UTC, ISO 8601
    mode      TEXT    NOT NULL,  -- pvp, bot_easy или bot_hard
    winner    TEXT,              -- X или O, NULL при ничьей
    moves     INTEGER NOT NULL   -- сколько ходов было сделано
);
