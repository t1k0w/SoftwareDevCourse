import random

from .board import other


def random_move(board):
    return random.choice(board.free_cells())


def minimax(board, turn, me, depth=0):
    """Оценка позиции для игрока me. Чем быстрее выигрыш, тем выше оценка."""
    win = board.winner()
    if win is not None:
        return 10 - depth if win == me else depth - 10
    if board.is_full():
        return 0

    scores = []
    for pos in board.free_cells():
        child = board.copy()
        child.place(pos, turn)
        scores.append(minimax(child, other(turn), me, depth + 1))
    return max(scores) if turn == me else min(scores)


def best_move(board, mark):
    if len(board.free_cells()) == 9:
        return 4  # на пустом поле центр всегда хороший ход
    best_pos, best_score = None, -100
    for pos in board.free_cells():
        child = board.copy()
        child.place(pos, mark)
        score = minimax(child, other(mark), mark, 1)
        if score > best_score:
            best_pos, best_score = pos, score
    return best_pos
