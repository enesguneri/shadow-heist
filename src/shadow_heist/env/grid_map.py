"""ASCII harita okuma ve doğrulama.

Haritalar `maps/*.txt` dosyalarında düz metin olarak tutulur. Böylece yeni bir seviye eklemek
kod değişikliği gerektirmez. Lejant:

    #  duvar          .  zemin           ~  gölge (görünme olasılığı düşük)
    E  giriş/çıkış    T  hazine          G  gardiyan başlangıcı
    1-9  gardiyanın devriye noktaları (sırasıyla ziyaret edilir)
"""

from collections import deque
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from shadow_heist.env.actions import ACTION_DELTAS, Action, Position

# Depo kökündeki maps/ klasörü (src/shadow_heist/env/grid_map.py → 3 üst dizin).
MAPS_DIR = Path(__file__).resolve().parents[3] / "maps"


class MapFormatError(ValueError):
    """Harita metni geçersiz olduğunda fırlatılır."""


class Tile(Enum):
    FLOOR = "."
    WALL = "#"
    SHADOW = "~"


# Özel işaretler (E, T, G, rakamlar) zemin hücresinin üzerine konmuş nesnelerdir.
_SPECIAL_SYMBOLS = {"E", "T", "G"}


@dataclass(frozen=True)
class GridMap:
    """Değişmez (immutable) harita. Ortamın statik kısmı: bölüm boyunca hiç değişmez."""

    name: str
    tiles: tuple[tuple[Tile, ...], ...]
    start: Position
    treasure: Position
    guard_start: Position | None
    waypoints: tuple[Position, ...]

    @property
    def height(self) -> int:
        return len(self.tiles)

    @property
    def width(self) -> int:
        return len(self.tiles[0])

    def in_bounds(self, pos: Position) -> bool:
        return 0 <= pos.row < self.height and 0 <= pos.col < self.width

    def tile_at(self, pos: Position) -> Tile:
        return self.tiles[pos.row][pos.col]

    def is_walkable(self, pos: Position) -> bool:
        return self.in_bounds(pos) and self.tile_at(pos) is not Tile.WALL

    def is_shadow(self, pos: Position) -> bool:
        return self.in_bounds(pos) and self.tile_at(pos) is Tile.SHADOW

    def walkable_positions(self) -> list[Position]:
        return [
            Position(r, c)
            for r in range(self.height)
            for c in range(self.width)
            if self.tiles[r][c] is not Tile.WALL
        ]

    def reachable_from(self, origin: Position) -> set[Position]:
        """Başlangıç hücresinden yürünerek ulaşılabilen tüm hücreler (BFS)."""
        seen = {origin}
        queue = deque([origin])
        while queue:
            current = queue.popleft()
            for action in (Action.UP, Action.DOWN, Action.LEFT, Action.RIGHT):
                nxt = current.moved(ACTION_DELTAS[action])
                if nxt not in seen and self.is_walkable(nxt):
                    seen.add(nxt)
                    queue.append(nxt)
        return seen

    @classmethod
    def from_string(cls, text: str, name: str = "unnamed") -> "GridMap":
        lines = [line.rstrip() for line in text.strip("\n").splitlines()]
        if not lines or not any(lines):
            raise MapFormatError(f"{name}: harita boş")

        width = len(lines[0])
        if any(len(line) != width for line in lines):
            raise MapFormatError(f"{name}: tüm satırlar aynı uzunlukta olmalı")

        tiles: list[tuple[Tile, ...]] = []
        specials: dict[str, list[Position]] = {s: [] for s in _SPECIAL_SYMBOLS}
        waypoints: dict[int, Position] = {}

        for r, line in enumerate(lines):
            row: list[Tile] = []
            for c, symbol in enumerate(line):
                pos = Position(r, c)
                if symbol in _SPECIAL_SYMBOLS:
                    specials[symbol].append(pos)
                    row.append(Tile.FLOOR)
                elif symbol.isdigit() and symbol != "0":
                    order = int(symbol)
                    if order in waypoints:
                        raise MapFormatError(f"{name}: devriye noktası {order} birden fazla")
                    waypoints[order] = pos
                    row.append(Tile.FLOOR)
                else:
                    try:
                        row.append(Tile(symbol))
                    except ValueError:
                        raise MapFormatError(
                            f"{name}: bilinmeyen sembol {symbol!r} (satır {r}, sütun {c})"
                        ) from None
            tiles.append(tuple(row))

        for symbol in ("E", "T"):
            if len(specials[symbol]) != 1:
                raise MapFormatError(
                    f"{name}: tam olarak bir {symbol!r} olmalı, bulunan: {len(specials[symbol])}"
                )
        if len(specials["G"]) > 1:
            raise MapFormatError(f"{name}: en fazla bir gardiyan ('G') olabilir")

        grid = cls(
            name=name,
            tiles=tuple(tiles),
            start=specials["E"][0],
            treasure=specials["T"][0],
            guard_start=specials["G"][0] if specials["G"] else None,
            waypoints=tuple(waypoints[k] for k in sorted(waypoints)),
        )
        grid._validate_border()
        if grid.treasure not in grid.reachable_from(grid.start):
            raise MapFormatError(f"{name}: hazineye girişten ulaşılamıyor")
        return grid

    @classmethod
    def from_file(cls, path: Path | str) -> "GridMap":
        path = Path(path)
        return cls.from_string(path.read_text(encoding="utf-8"), name=path.stem)

    def _validate_border(self) -> None:
        # Kenarların duvar olması, hareket kodunda "harita dışına çıkma" kontrolünü gereksiz kılar.
        border = [*self.tiles[0], *self.tiles[-1], *(row[0] for row in self.tiles)]
        border += [row[-1] for row in self.tiles]
        if any(tile is not Tile.WALL for tile in border):
            raise MapFormatError(f"{self.name}: haritanın dış kenarı tamamen duvar olmalı")


def load_level(level: str) -> GridMap:
    """`maps/` klasöründen seviye yükler. Örnek: `load_level("level_01")`."""
    return GridMap.from_file(MAPS_DIR / f"{level}.txt")
