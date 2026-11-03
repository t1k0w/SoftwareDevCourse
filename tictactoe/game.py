from .board import Board, X, other


class Game:
    def __init__(self, first=X):
        self.board = Board()
        self.turn = first
        self.moves = 0

    def move(self, pos):
        if self.over:
            raise RuntimeError("игра уже закончена")
        self.board.place(pos, self.turn)
        self.moves += 1
        self.turn = other(self.turn)

    @property
    def winner(self):
        return self.board.winner()

    @property
    def over(self):
        return self.board.is_over()
