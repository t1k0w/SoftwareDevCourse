from tictactoe.board import Board, EMPTY as E, X, O
from tictactoe.bot import best_move, random_move


def test_random_move_is_free():
    board = Board([X, O, X,
                   E, E, O,
                   X, O, E])
    for _ in range(20):
        assert random_move(board) in (3, 4, 8)


def test_bot_takes_win():
    board = Board([X, O, X,
                   O, O, X,
                   X, E, E])
    assert best_move(board, O) == 7


def test_bot_blocks():
    board = Board([X, X, E,
                   E, O, E,
                   E, E, E])
    assert best_move(board, O) == 2


def test_bot_vs_bot_is_draw():
    board = Board()
    board.place(4, X)
    turn = O
    while not board.is_over():
        board.place(best_move(board, turn), turn)
        turn = X if turn == O else O
    assert board.winner() is None


def test_bot_opens_with_center():
    assert best_move(Board(), X) == 4


def test_bot_prefers_quick_win():
    board = Board([X, X, E,
                   O, O, E,
                   E, E, E])
    assert best_move(board, O) == 5
