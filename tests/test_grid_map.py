"""Harita okuma ve doğrulama testleri."""

import pytest

from shadow_heist.env.actions import Position
from shadow_heist.env.grid_map import GridMap, MapFormatError, Tile, load_level

SMALL_MAP = """
#######
#E.~.T#
#.#G1.#
#..2..#
#######
"""


def test_parses_special_cells_and_size():
    grid = GridMap.from_string(SMALL_MAP, name="small")
    assert (grid.height, grid.width) == (5, 7)
    assert grid.start == Position(1, 1)
    assert grid.treasure == Position(1, 5)
    assert grid.guard_start == Position(2, 3)
    assert grid.waypoints == (Position(2, 4), Position(3, 3))


def test_tile_types():
    grid = GridMap.from_string(SMALL_MAP)
    assert grid.tile_at(Position(0, 0)) is Tile.WALL
    assert grid.is_shadow(Position(1, 3))
    # Özel işaretlerin altı zemindir ve üzerinde yürünebilir.
    assert grid.tile_at(grid.start) is Tile.FLOOR
    assert grid.is_walkable(grid.treasure)
    assert not grid.is_walkable(Position(2, 2))
    assert not grid.is_walkable(Position(-1, 0))


def test_waypoints_are_ordered_by_digit_not_position():
    text = """
######
#E2.T#
#..1.#
######
"""
    grid = GridMap.from_string(text)
    assert grid.waypoints == (Position(2, 3), Position(1, 2))


def test_guard_is_optional():
    grid = GridMap.from_string("#####\n#E.T#\n#####")
    assert grid.guard_start is None
    assert grid.waypoints == ()


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "boş"),
        ("#####\n#E.T#\n####", "aynı uzunlukta"),
        ("#####\n#E?T#\n#####", "bilinmeyen sembol"),
        ("#####\n#..T#\n#####", "'E'"),
        ("#####\n#ETT#\n#####", "'T'"),
        ("######\n#EGGT#\n######", "en fazla bir gardiyan"),
        ("######\n#E11T#\n######", "birden fazla"),
        ("#####\n.E.T#\n#####", "dış kenarı"),
        ("#####\n#E#T#\n#####", "ulaşılamıyor"),
    ],
)
def test_invalid_maps_are_rejected(text, message):
    with pytest.raises(MapFormatError, match=message):
        GridMap.from_string(text)


def test_reachable_from_ignores_walls():
    grid = GridMap.from_string("######\n#E.#T#\n#..#.#\n#....#\n######")
    reachable = grid.reachable_from(grid.start)
    assert grid.treasure in reachable
    assert Position(1, 3) not in reachable


@pytest.mark.parametrize(("level", "size"), [("level_01", 8), ("level_02", 12)])
def test_shipped_levels_load(level, size):
    grid = load_level(level)
    assert (grid.height, grid.width) == (size, size)
    assert grid.guard_start is not None
    assert len(grid.waypoints) >= 2
    # Gardiyan ve tüm devriye noktaları da girişle aynı bağlı bölgede olmalı.
    reachable = grid.reachable_from(grid.start)
    assert grid.guard_start in reachable
    assert all(wp in reachable for wp in grid.waypoints)
