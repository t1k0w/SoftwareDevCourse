import pytest

from tictactoe.board import X, O
from tictactoe.game import Game


def test_turns_alternate():
    game = Game()
    assert game.turn == X
    game.move(0)
    assert game.turn == O
    game.move(1)
    assert game.turn == X


def test_win_ends_game():
    game = Game()
    for pos in (0, 3, 1, 4, 2):
        game.move(pos)
    assert game.over
    assert game.winner == X
    with pytest.raises(RuntimeError):
        game.move(8)


def test_moves_counter():
    game = Game()
    game.move(0)
    game.move(1)
    assert game.moves == 2


def test_undo():
    game = Game()
    game.move(4)
    game.move(0)
    game.undo()
    assert game.board.is_free(0)
    assert game.turn == O
    assert game.history == [4]
