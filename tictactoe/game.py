from .board import Board, EMPTY, X, other


class Game:
    def __init__(self, first=X):
        self.board = Board()
        self.turn = first
        self.history = []

    @property
    def moves(self):
        return len(self.history)

    def move(self, pos):
        if self.over:
            raise RuntimeError("игра уже закончена")
        self.board.place(pos, self.turn)
        self.history.append(pos)
        self.turn = other(self.turn)

    def undo(self):
        if not self.history:
            raise RuntimeError("нечего отменять")
        pos = self.history.pop()
        self.board.cells[pos] = EMPTY
        self.turn = other(self.turn)

    @property
    def winner(self):
        return self.board.winner()

    @property
    def over(self):
        return self.board.is_over()
