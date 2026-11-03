EMPTY = " "
X = "X"
O = "O"

WIN_LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),  # строки
    (0, 3, 6), (1, 4, 7), (2, 5, 8),  # столбцы
    (0, 4, 8), (2, 4, 6),             # диагонали
)


def other(mark):
    return O if mark == X else X


class Board:
    def __init__(self, cells=None):
        self.cells = list(cells) if cells is not None else [EMPTY] * 9

    def copy(self):
        return Board(self.cells)

    def is_free(self, pos):
        return self.cells[pos] == EMPTY

    def free_cells(self):
        return [i for i, cell in enumerate(self.cells) if cell == EMPTY]

    def place(self, pos, mark):
        if not 0 <= pos < 9:
            raise ValueError("клетка вне поля")
        if not self.is_free(pos):
            raise ValueError("клетка уже занята")
        self.cells[pos] = mark

    def winner(self):
        for a, b, c in WIN_LINES:
            if self.cells[a] != EMPTY and self.cells[a] == self.cells[b] == self.cells[c]:
                return self.cells[a]
        return None

    def is_full(self):
        return EMPTY not in self.cells

    def is_over(self):
        return self.winner() is not None or self.is_full()

    def __str__(self):
        shown = [cell if cell != EMPTY else str(i + 1) for i, cell in enumerate(self.cells)]
        rows = []
        for r in range(3):
            rows.append(" " + " | ".join(shown[r * 3:r * 3 + 3]))
        return "\n---+---+---\n".join(rows)
