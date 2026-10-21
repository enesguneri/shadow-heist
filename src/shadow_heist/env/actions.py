"""Eylem uzayı (A), yönler ve ızgara üzerindeki konum tipi."""

from enum import IntEnum
from typing import NamedTuple


class Position(NamedTuple):
    """Izgara üzerinde bir hücre. (0, 0) sol üst köşedir; satır aşağı doğru artar."""

    row: int
    col: int

    def moved(self, delta: tuple[int, int]) -> "Position":
        return Position(self.row + delta[0], self.col + delta[1])

    def manhattan(self, other: "Position") -> int:
        return abs(self.row - other.row) + abs(self.col - other.col)


class Direction(IntEnum):
    """Gardiyanın baktığı yön (pusula yönleri)."""

    NORTH = 0
    EAST = 1
    SOUTH = 2
    WEST = 3

    @property
    def delta(self) -> tuple[int, int]:
        return DIRECTION_DELTAS[self]

    @property
    def arrow(self) -> str:
        return "^>v<"[self]

    @classmethod
    def from_delta(cls, delta: tuple[int, int]) -> "Direction":
        return _DELTA_TO_DIRECTION[delta]

    @classmethod
    def toward(cls, source: Position, target: Position) -> "Direction | None":
        """Kaynaktan hedefe en çok yaklaştıran yön; eşitlikte dikey eksen seçilir."""
        dr, dc = target.row - source.row, target.col - source.col
        if dr == 0 and dc == 0:
            return None
        if abs(dr) >= abs(dc):
            return cls.SOUTH if dr > 0 else cls.NORTH
        return cls.EAST if dc > 0 else cls.WEST


DIRECTION_DELTAS: dict[Direction, tuple[int, int]] = {
    Direction.NORTH: (-1, 0),
    Direction.EAST: (0, 1),
    Direction.SOUTH: (1, 0),
    Direction.WEST: (0, -1),
}
_DELTA_TO_DIRECTION = {delta: direction for direction, delta in DIRECTION_DELTAS.items()}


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
