from .board import O, X
from .bot import best_move, random_move
from .game import Game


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
    while not game.over:
        print(game.board)
        print()
        if vs_bot and game.turn != human:
            if easy:
                pos = random_move(game.board)
            else:
                pos = best_move(game.board, game.turn)
            print(f"Компьютер ставит {game.turn} в клетку {pos + 1}")
        else:
            pos = ask_move(game)
        game.move(pos)

    print(game.board)
    print("Игра окончена.")
    if game.winner:
        name = "крестики" if game.winner == X else "нолики"
        print(f"Победили {name}!")
    else:
        print("Ничья!")
    return game.winner


def main():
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


if __name__ == "__main__":
    main()
