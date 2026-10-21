"""Görme modeli testleri: Bresenham, görüş hattı, görüş konisi ve görülme olasılığı."""

import pytest

from shadow_heist.config import GuardConfig
from shadow_heist.env.actions import Direction, Position
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.vision import (
    bresenham_line,
    can_see,
    detection_probability,
    has_line_of_sight,
    in_view_cone,
    visible_cells,
)

# 11×11 açık oda; gardiyan testlerde ortadaki (5,5) hücresinde kabul edilir.
OPEN_ROOM = "\n".join(
    ["###########"] + ["#E........#"] + ["#.........#"] * 7 + ["#........T#"] + ["###########"]
)
# Aynı oda; gardiyanın sağında (5,8)'de bir duvar, solunda (5,2)'de bir gölge hücresi var.
WALLED_ROOM = OPEN_ROOM.splitlines()
WALLED_ROOM[5] = "#.~.....#.#"
WALLED_ROOM = "\n".join(WALLED_ROOM)

CENTER = Position(5, 5)
CONFIG = GuardConfig(vision_range=4.0, fov_degrees=90.0)


@pytest.fixture
def room() -> GridMap:
    return GridMap.from_string(OPEN_ROOM)


@pytest.fixture
def walled() -> GridMap:
    return GridMap.from_string(WALLED_ROOM)


def test_bresenham_includes_endpoints_and_is_contiguous():
    line = bresenham_line(Position(0, 0), Position(3, 5))
    assert line[0] == Position(0, 0)
    assert line[-1] == Position(3, 5)
    for a, b in zip(line, line[1:], strict=False):
        assert max(abs(a.row - b.row), abs(a.col - b.col)) == 1


def test_bresenham_straight_and_diagonal_lines():
    assert bresenham_line(Position(2, 1), Position(2, 4)) == [
        Position(2, 1),
        Position(2, 2),
        Position(2, 3),
        Position(2, 4),
    ]
    assert bresenham_line(Position(0, 0), Position(2, 2)) == [
        Position(0, 0),
        Position(1, 1),
        Position(2, 2),
    ]


def test_wall_blocks_line_of_sight(walled):
    assert not has_line_of_sight(walled, CENTER, Position(5, 9))
    assert has_line_of_sight(walled, CENTER, Position(5, 7))  # Uç noktanın kendisi sayılmaz.
    assert has_line_of_sight(walled, CENTER, Position(5, 1))


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        (Position(5, 7), True),  # Tam karşıda.
        (Position(5, 9), True),  # Menzil sınırında (mesafe 4).
        (Position(3, 7), True),  # Tam 45°: koninin kenarı dahil.
        (Position(2, 7), False),  # 45°'den geniş açı.
        (Position(5, 3), False),  # Arkasında.
        (Position(4, 5), False),  # Hemen yanında ama 90° açıda.
        (Position(8, 8), False),  # Açı uygun ama menzil dışında (mesafe ≈ 4.24).
    ],
)
def test_view_cone_facing_east(target, expected):
    assert in_view_cone(CENTER, Direction.EAST, target, CONFIG) is expected


def test_view_cone_follows_facing_direction():
    target = Position(3, 5)  # Gardiyanın 2 hücre kuzeyi.
    assert in_view_cone(CENTER, Direction.NORTH, target, CONFIG)
    assert not in_view_cone(CENTER, Direction.SOUTH, target, CONFIG)
    assert not in_view_cone(CENTER, Direction.EAST, target, CONFIG)


def test_can_see_requires_cone_and_line_of_sight(walled):
    assert can_see(walled, CENTER, Direction.EAST, Position(5, 7), CONFIG)
    assert not can_see(walled, CENTER, Direction.EAST, Position(5, 9), CONFIG)  # Duvar arkası.
    assert not can_see(walled, CENTER, Direction.WEST, Position(5, 7), CONFIG)  # Arkasında.


def test_detection_probability_decreases_with_distance(room):
    config = GuardConfig(detect_prob_near=1.0, detect_prob_far=0.4, vision_range=4.0)
    probabilities = [
        detection_probability(room, CENTER, Position(5, 5 + d), config) for d in (1, 2, 3, 4)
    ]
    assert probabilities[0] == pytest.approx(1.0)
    assert probabilities[-1] == pytest.approx(0.4)
    assert probabilities == sorted(probabilities, reverse=True)


def test_shadow_reduces_detection_probability(walled):
    config = GuardConfig(detect_prob_near=1.0, detect_prob_far=1.0, shadow_factor=0.3)
    in_shadow = detection_probability(walled, CENTER, Position(5, 2), config)
    in_light = detection_probability(walled, CENTER, Position(5, 3), config)
    assert in_light == pytest.approx(1.0)
    assert in_shadow == pytest.approx(0.3)


def test_visible_cells_matches_can_see(walled):
    cells = visible_cells(walled, CENTER, Direction.EAST, CONFIG)
    assert Position(5, 7) in cells
    assert Position(5, 9) not in cells  # Duvar arkası.
    assert Position(5, 3) not in cells  # Arkası.
    assert Position(5, 8) not in cells  # Duvarın kendisi.
    assert all(can_see(walled, CENTER, Direction.EAST, c, CONFIG) for c in cells)
