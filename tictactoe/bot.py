import random

from .board import other


def random_move(board):
    return random.choice(board.free_cells())


def minimax(board, turn, me):
    """Оценка позиции для игрока me: 1 - выигрыш, 0 - ничья, -1 - проигрыш."""
    win = board.winner()
    if win is not None:
        return 1 if win == me else -1
    if board.is_full():
        return 0

    scores = []
    for pos in board.free_cells():
        child = board.copy()
        child.place(pos, turn)
        scores.append(minimax(child, other(turn), me))
    return max(scores) if turn == me else min(scores)


def best_move(board, mark):
    if len(board.free_cells()) == 9:
        return 4  # на пустом поле центр всегда хороший ход
    best_pos, best_score = None, -2
    for pos in board.free_cells():
        child = board.copy()
        child.place(pos, mark)
        score = minimax(child, other(mark), mark)
        if score > best_score:
            best_pos, best_score = pos, score
    return best_pos
