"""Eylem uzayı (A) ve ızgara üzerindeki konum tipi."""

from enum import IntEnum
from typing import NamedTuple


class Position(NamedTuple):
    """Izgara üzerinde bir hücre. (0, 0) sol üst köşedir; satır aşağı doğru artar."""

    row: int
    col: int

    def moved(self, delta: tuple[int, int]) -> "Position":
        return Position(self.row + delta[0], self.col + delta[1])


class Action(IntEnum):
    """Hırsızın yapabildiği eylemler.

    IntEnum seçildi çünkü Q-tablosunda eylemler doğrudan dizi indisi olarak kullanılacak.
    """

    UP = 0
    DOWN = 1
    LEFT = 2
    RIGHT = 3
    WAIT = 4


NUM_ACTIONS = len(Action)

# Her eylemin (satır, sütun) cinsinden yer değiştirmesi.
ACTION_DELTAS: dict[Action, tuple[int, int]] = {
    Action.UP: (-1, 0),
    Action.DOWN: (1, 0),
    Action.LEFT: (0, -1),
    Action.RIGHT: (0, 1),
    Action.WAIT: (0, 0),
}

# Kayma (slip) olduğunda hareketin sapabileceği iki dik yön.
PERPENDICULAR: dict[Action, tuple[Action, Action]] = {
    Action.UP: (Action.LEFT, Action.RIGHT),
    Action.DOWN: (Action.LEFT, Action.RIGHT),
    Action.LEFT: (Action.UP, Action.DOWN),
    Action.RIGHT: (Action.UP, Action.DOWN),
}
