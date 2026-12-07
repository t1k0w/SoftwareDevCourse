import argparse
import logging
import sqlite3
import sys
import time
import uuid
from collections import namedtuple

from .board import O, X
from .bot import best_move, random_move
from .config import load_settings
from .game import Game
from .logs import LOGGER_NAME, log_event, setup_logging
from .migrate import MigrationError, backup_name, migrate
from .storage import average_duration_ms, connect, recent_games, save_game, stats

log = logging.getLogger(LOGGER_NAME)

GameResult = namedtuple("GameResult", "game_id mode winner moves duration_ms")


def mode_name(vs_bot, easy):
    if not vs_bot:
        return "pvp"
    return "bot_easy" if easy else "bot_hard"


def ask_move(game):
    while True:
        raw = input(f"Игрок {game.turn}, ваш ход (1-9, q - выход): ").strip()
        if raw.lower() == "q":
            raise SystemExit("Игра прервана")
        if not raw.isdigit() or not 1 <= int(raw) <= 9:
            print("Нужно число от 1 до 9")
            continue
        pos = int(raw) - 1
        if not game.board.is_free(pos):
            print("Эта клетка уже занята")
            continue
        return pos


def play(vs_bot=True, human=X, easy=False):
    game = Game()
    game_id = uuid.uuid4().hex[:12]
    mode = mode_name(vs_bot, easy)
    started = time.monotonic()
    log_event(log, logging.INFO, "game_started", game_id=game_id,
              mode=mode, human=human if vs_bot else None)
    while not game.over:
        print(game.board)
        print()
        if vs_bot and game.turn != human:
            if easy:
                pos = random_move(game.board)
            else:
                pos = best_move(game.board, game.turn)
            print(f"Компьютер ставит {game.turn} в клетку {pos + 1}")
            by = "bot"
        else:
            pos = ask_move(game)
            by = "human"
        log_event(log, logging.DEBUG, "move", game_id=game_id, player=game.turn,
                  cell=pos + 1, by=by)
        game.move(pos)

    print(game.board)
    print("Игра окончена.")
    if game.winner:
        name = "крестики" if game.winner == X else "нолики"
        print(f"Победили {name}!")
    else:
        print("Ничья!")
    result = GameResult(game_id, mode, game.winner, game.moves,
                        int((time.monotonic() - started) * 1000))
    log_event(log, logging.INFO, "game_finished", game_id=game_id,
              winner=result.winner or "draw", moves=result.moves,
              duration_ms=result.duration_ms)
    return result


def save_result(conn, result):
    """Сохраняет результат партии в базу."""
    try:
        save_game(conn, result.mode, result.winner, result.moves, result.duration_ms)
    except sqlite3.Error as error:
        # Операция не удалась, но играть дальше можно: это ERROR, а не CRITICAL
        log_event(log, logging.ERROR, "game_save_failed", game_id=result.game_id,
                  error=str(error))
        print(f"Не удалось сохранить результат: {error}")
        return
    log_event(log, logging.DEBUG, "game_saved", game_id=result.game_id)


def open_database(settings):
    """Открывает базу и применяет новые миграции. При ошибке выходит с кодом 1."""
    try:
        conn = connect(settings.db_path)
        migrate(conn, backup_to=backup_name(settings.db_path))
    except (sqlite3.Error, MigrationError) as error:
        log_event(log, logging.CRITICAL, "database_unavailable",
                  db_path=settings.db_path, error=str(error))
        print(f"Не удалось открыть базу {settings.db_path}: {error}", file=sys.stderr)
        raise SystemExit(1) from None
    return conn


def format_duration(ms):
    """12345 -> '12.3 с'. None - длительность не записана (старые партии)."""
    return "-" if ms is None else f"{ms / 1000:.1f} с"


def show_stats(conn):
    totals = stats(conn)
    total = sum(totals.values())
    if not total:
        print("Сыгранных партий пока нет.")
        return
    print(f"Всего партий: {total}")
    print(f"  победы X: {totals['X']}")
    print(f"  победы O: {totals['O']}")
    print(f"  ничьи:    {totals['draw']}")
    average = average_duration_ms(conn)
    if average is not None:
        print(f"Средняя длительность партии: {format_duration(average)}")
    print("Последние партии:")
    for played_at, mode, outcome, moves, duration_ms in recent_games(conn):
        outcome = "ничья" if outcome == "draw" else f"победа {outcome}"
        print(f"  {played_at}  {mode:<8}  {outcome:<9}  ходов: {moves}  "
              f"время: {format_duration(duration_ms)}")


def session(conn):
    """Серия партий с выбранными настройками, пока игрок не откажется."""
    answer = input("Играть против компьютера? [Y/n] ").strip().lower()
    vs_bot = answer != "n"
    easy = vs_bot and input("Лёгкий уровень? [y/N] ").strip().lower() == "y"
    human = X
    if vs_bot and input("Играть за нолики? [y/N] ").strip().lower() == "y":
        human = O
    score = {X: 0, O: 0, None: 0}
    try:
        while True:
            result = play(vs_bot=vs_bot, human=human, easy=easy)
            save_result(conn, result)
            score[result.winner] += 1
            print(f"Счёт: X {score[X]} - O {score[O]}, ничьих {score[None]}")
            if input("Ещё партию? [Y/n] ").strip().lower() == "n":
                break
    except (KeyboardInterrupt, EOFError):
        print("\nПока!")
    except Exception:
        # Процесс дальше работать не может: пишем всё, что знаем, и падаем
        log.critical("app_crashed", exc_info=True)
        raise
    finally:
        log_event(log, logging.INFO, "app_stopped",
                  x_wins=score[X], o_wins=score[O], draws=score[None])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tictactoe", description="Крестики-нолики в консоли.")
    parser.add_argument("--stats", action="store_true",
                        help="показать статистику сыгранных партий и выйти")
    args = parser.parse_args(argv)

    settings = load_settings()
    setup_logging(settings)
    log_event(log, logging.INFO, "app_started", **settings.describe())
    conn = open_database(settings)
    try:
        if args.stats:
            show_stats(conn)
        else:
            session(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
