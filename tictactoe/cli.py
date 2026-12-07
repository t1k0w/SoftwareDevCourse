import logging
import sys
import time
import uuid

from .board import O, X
from .bot import best_move, random_move
from .config import ConfigError, Settings
from .game import Game
from .logs import LOGGER_NAME, log_event, setup_logging

log = logging.getLogger(LOGGER_NAME)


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
    started = time.monotonic()
    log_event(log, logging.INFO, "game_started", game_id=game_id,
              mode=mode_name(vs_bot, easy), human=human if vs_bot else None)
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
    log_event(log, logging.INFO, "game_finished", game_id=game_id,
              winner=game.winner or "draw", moves=game.moves,
              duration_ms=int((time.monotonic() - started) * 1000))
    return game.winner


def load_settings():
    """Настройки из окружения. При ошибке выходим с кодом 2 и понятным текстом."""
    try:
        return Settings.from_env()
    except ConfigError as error:
        print(f"Ошибка конфигурации:\n{error}", file=sys.stderr)
        raise SystemExit(2) from None


def main():
    settings = load_settings()
    setup_logging(settings)
    log_event(log, logging.INFO, "app_started", **settings.describe())

    answer = input("Играть против компьютера? [Y/n] ").strip().lower()
    vs_bot = answer != "n"
    easy = vs_bot and input("Лёгкий уровень? [y/N] ").strip().lower() == "y"
    human = X
    if vs_bot and input("Играть за нолики? [y/N] ").strip().lower() == "y":
        human = O
    score = {X: 0, O: 0, None: 0}
    try:
        while True:
            score[play(vs_bot=vs_bot, human=human, easy=easy)] += 1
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


if __name__ == "__main__":
    main()
