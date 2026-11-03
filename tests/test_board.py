import pytest

from tictactoe.board import Board, EMPTY, X, O, other


def test_new_board_is_empty():
    board = Board()
    assert board.cells == [EMPTY] * 9
    assert board.free_cells() == list(range(9))


def test_place_mark():
    board = Board()
    board.place(4, X)
    assert board.cells[4] == X
    assert not board.is_free(4)


def test_place_on_taken_cell():
    board = Board()
    board.place(0, X)
    with pytest.raises(ValueError):
        board.place(0, O)


def test_place_out_of_range():
    with pytest.raises(ValueError):
        Board().place(9, X)


@pytest.mark.parametrize("line", [(0, 1, 2), (2, 5, 8), (0, 4, 8), (2, 4, 6)])
def test_winner(line):
    board = Board()
    for pos in line:
        board.place(pos, O)
    assert board.winner() == O
    assert board.is_over()


def test_draw():
    board = Board([X, O, X,
                   X, O, O,
                   O, X, X])
    assert board.winner() is None
    assert board.is_full()
    assert board.is_over()


def test_other():
    assert other(X) == O
    assert other(O) == X


def test_str_shows_cell_numbers():
    board = Board()
    board.place(0, X)
    assert str(board).splitlines()[0] == " X | 2 | 3"


def test_free_cells_after_moves():
    board = Board()
    board.place(0, X)
    board.place(8, O)
    assert board.free_cells() == [1, 2, 3, 4, 5, 6, 7]


def test_copy_is_independent():
    board = Board()
    clone = board.copy()
    clone.place(0, X)
    assert board.is_free(0)


def test_winning_line():
    board = Board()
    for pos in (2, 4, 6):
        board.place(pos, X)
    assert board.winning_line() == (2, 4, 6)
    assert Board().winning_line() is None
