"""Gardiyanın görme modeli: görüş konisi, görüş hattı (line of sight) ve görülme olasılığı.

Bir hücrenin "görülebilir" olması için üç koşul gerekir:
    1. Menzil içinde olmalı (Öklid mesafesi ≤ vision_range),
    2. Görüş konisinin içinde olmalı (bakılan yönle arasındaki açı ≤ fov / 2),
    3. Arada duvar olmamalı (Bresenham doğrusu üzerinde duvar yok).

Görülebilir olmak, görülmek demek değildir: görülme bir olasılıktır (mesafe ve gölgeye bağlı).
"""

import math

from shadow_heist.config import GuardConfig
from shadow_heist.env.actions import Direction, Position
from shadow_heist.env.grid_map import GridMap


def bresenham_line(start: Position, end: Position) -> list[Position]:
    """İki hücre arasındaki düz çizginin geçtiği hücreler (uçlar dahil).

    Bresenham algoritması yalnızca tam sayı işlemleriyle, bir doğruya en yakın hücreleri seçer.
    Bilgisayar grafiklerinde ekrana çizgi çizmek için geliştirilmiştir (1965).
    """
    r0, c0 = start
    r1, c1 = end
    dr, dc = abs(r1 - r0), abs(c1 - c0)
    step_r = 1 if r1 > r0 else -1
    step_c = 1 if c1 > c0 else -1
    error = dc - dr
    cells = [Position(r0, c0)]
    while (r0, c0) != (r1, c1):
        doubled = 2 * error
        if doubled > -dr:
            error -= dr
            c0 += step_c
        if doubled < dc:
            error += dc
            r0 += step_r
        cells.append(Position(r0, c0))
    return cells


def has_line_of_sight(grid_map: GridMap, start: Position, end: Position) -> bool:
    """Uçlar arasındaki hücrelerin hiçbiri duvar değilse görüş hattı açıktır."""
    return all(grid_map.is_walkable(cell) for cell in bresenham_line(start, end)[1:-1])


def in_view_cone(guard: Position, facing: Direction, target: Position, config: GuardConfig) -> bool:
    """Hedef, gardiyanın görüş konisi ve menzili içinde mi? (Duvarları dikkate almaz.)"""
    dr, dc = target.row - guard.row, target.col - guard.col
    distance = math.hypot(dr, dc)
    if distance == 0:
        return True
    if distance > config.vision_range:
        return False
    fr, fc = facing.delta
    # Bakış yönü ile hedef yönü arasındaki açının kosinüsü (birim vektörlerin iç çarpımı).
    cos_angle = (dr * fr + dc * fc) / distance
    return cos_angle >= math.cos(math.radians(config.fov_degrees / 2)) - 1e-9


def can_see(
    grid_map: GridMap, guard: Position, facing: Direction, target: Position, config: GuardConfig
) -> bool:
    return in_view_cone(guard, facing, target, config) and has_line_of_sight(
        grid_map, guard, target
    )


def detection_probability(
    grid_map: GridMap, guard: Position, target: Position, config: GuardConfig
) -> float:
    """Görülebilir bir hedefin bu adımda gerçekten fark edilme olasılığı.

    Bitişikte `detect_prob_near`, menzil sınırında `detect_prob_far`; arası doğrusal azalır.
    Hedef gölgedeyse olasılık `shadow_factor` ile çarpılır.
    """
    distance = math.hypot(target.row - guard.row, target.col - guard.col)
    span = max(config.vision_range - 1.0, 1e-9)
    t = min(max((distance - 1.0) / span, 0.0), 1.0)
    probability = config.detect_prob_near + t * (config.detect_prob_far - config.detect_prob_near)
    if grid_map.is_shadow(target):
        probability *= config.shadow_factor
    return probability


def visible_cells(
    grid_map: GridMap, guard: Position, facing: Direction, config: GuardConfig
) -> set[Position]:
    """Gardiyanın şu an görebildiği tüm yürünebilir hücreler (görselleştirme ve analiz için)."""
    reach = math.ceil(config.vision_range)
    cells = set()
    for r in range(guard.row - reach, guard.row + reach + 1):
        for c in range(guard.col - reach, guard.col + reach + 1):
            cell = Position(r, c)
            if grid_map.is_walkable(cell) and can_see(grid_map, guard, facing, cell, config):
                cells.add(cell)
    return cells
