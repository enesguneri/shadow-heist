"""Haritadan bağımsız bakış: ajanın durumu, hangi haritada olduğundan bağımsız sayılarla anlatılır.

`state_encoder` hırsızın MUTLAK hücresini kullanır ("3. satır, 5. sütun"); öğrenilen bilgi bu yüzden
başka haritada işe yaramaz. Burada onun yerine her hamle için göreli sorular sorulur: hedefe
yaklaştırıyor mu, gardiyan orayı görüyor mu, gölge mi? Bu soruların anlamı her haritada aynıdır.

Ajan müzenin planını (hedefe kalan yol) ve gardiyanın görüş alanını bilir (karar 6.2).
"""

from collections import deque

import numpy as np

from shadow_heist.config import GuardConfig
from shadow_heist.env.actions import ACTION_DELTAS, NUM_ACTIONS, Action, Direction, Position
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.guard import GuardMode, GuardView
from shadow_heist.env.state_encoder import StateKey, bucket
from shadow_heist.env.stealth_env import Observation
from shadow_heist.env.vision import detection_probability, visible_cells

PER_ACTION = 7
COMMON = 14
FEATURE_SIZE = NUM_ACTIONS * PER_ACTION + COMMON

_DELTAS = [ACTION_DELTAS[action] for action in Action]
_DISTANCE_SCALE = 30.0  # Yol uzunlukları buna bölünür (12×12'de en uzun yollar ~25–30).
_OFFSET_SCALE = 8.0
_FAR = 99  # Gardiyan yoksa "çok uzakta".


class MapKnowledge:
    """Bir haritanın planı ve gardiyanın görüş alanı; hesaplar bir kez yapılıp saklanır."""

    def __init__(self, grid_map: GridMap, guard: GuardConfig | None = None) -> None:
        self.grid_map = grid_map
        self.guard = guard or GuardConfig()
        self._to_treasure = self._distances(grid_map.treasure)
        self._to_exit = self._distances(grid_map.start)
        self._visibility: dict[tuple[Position, Direction], dict[Position, float]] = {}

    # ------------------------------------------------------------------ plan
    def _distances(self, goal: Position) -> np.ndarray:
        """Her hücreden hedefe en kısa yol (BFS); ulaşılamayan hücreler ve duvarlar -1."""
        distances = np.full((self.grid_map.height, self.grid_map.width), -1)
        distances[goal] = 0
        queue = deque([goal])
        while queue:
            cell = queue.popleft()
            for delta in _DELTAS:
                neighbour = cell.moved(delta)
                if distances[neighbour] < 0 and self.grid_map.is_walkable(neighbour):
                    distances[neighbour] = distances[cell] + 1
                    queue.append(neighbour)
        return distances

    def remaining_path(self, observation: Observation) -> int:
        """Görevin bitmesine kalan yol: hazineye, oradan çıkışa."""
        if observation.has_item:
            return int(self._to_exit[observation.thief])
        to_treasure = self._to_treasure[observation.thief]
        return int(to_treasure + self._to_exit[self.grid_map.treasure])

    # ------------------------------------------------------------------ gardiyan
    def _seen(self, position: Position, facing: Direction) -> dict[Position, float]:
        """Gardiyan bu konum ve yöndeyken görebildiği hücreler → fark edilme olasılığı."""
        key = (position, facing)
        if key not in self._visibility:
            cells = visible_cells(self.grid_map, position, facing, self.guard)
            self._visibility[key] = {
                cell: detection_probability(self.grid_map, position, cell, self.guard)
                for cell in cells
            }
        return self._visibility[key]

    def _threat(self, guard: GuardView | None) -> tuple[dict, dict]:
        """(şu an, gardiyan bir adım ilerlerse) görülen hücreler."""
        if guard is None:
            return {}, {}
        ahead = guard.position.moved(guard.facing.delta)
        if not self.grid_map.is_walkable(ahead):
            ahead = guard.position
        return self._seen(guard.position, guard.facing), self._seen(ahead, guard.facing)

    # ------------------------------------------------------------------ bakışlar
    def features(self, observation: Observation) -> np.ndarray:
        """Sinir ağının girdisi: FEATURE_SIZE sayı, kabaca [-1, 1] aralığında."""
        thief, guard = observation.thief, observation.guard
        goal = self._to_exit if observation.has_item else self._to_treasure
        here = goal[thief]
        now, soon = self._threat(guard)
        x = np.zeros(FEATURE_SIZE, dtype=np.float32)
        for i, delta in enumerate(_DELTAS):
            target = thief.moved(delta)
            walkable = self.grid_map.is_walkable(target)
            if not walkable:
                target = thief
            distance = _FAR if guard is None else target.manhattan(guard.position)
            j = i * PER_ACTION
            x[j] = walkable
            x[j + 1] = here - goal[target]  # +1 yaklaştırır, -1 uzaklaştırır
            x[j + 2] = now.get(target, 0.0)
            x[j + 3] = soon.get(target, 0.0)
            x[j + 4] = 1.0 / (1 + distance)
            x[j + 5] = self.grid_map.is_shadow(target)
            x[j + 6] = distance <= self.guard.hearing_radius
        j = NUM_ACTIONS * PER_ACTION
        if guard is not None:
            rows, cols = guard.position.row - thief.row, guard.position.col - thief.col
            x[j] = min(max(rows / _OFFSET_SCALE, -1.0), 1.0)
            x[j + 1] = min(max(cols / _OFFSET_SCALE, -1.0), 1.0)
            x[j + 2 + int(guard.facing)] = 1.0
            x[j + 6] = guard.mode is GuardMode.INVESTIGATE
            x[j + 7] = guard.suspicion / self.guard.alarm_threshold
            x[j + 11] = abs(rows) + abs(cols) <= self.guard.hearing_radius
            x[j + 12] = rows == 0
            x[j + 13] = cols == 0
        x[j + 8] = observation.has_item
        x[j + 9] = min(here / _DISTANCE_SCALE, 1.0)
        x[j + 10] = now.get(thief, 0.0)
        return x

    def relative_key(self, observation: Observation) -> StateKey:
        """Aynı bakışın tablo için kaba hali: Q-tablosunun anahtarı olabilecek ayrık bir demet.

        (4 yön: 0 duvar / 1 uzaklaştırır / 2 yaklaştırır, tehlikeli hamleler, gardiyanın göreli
        kovası, araştırıyor mu, hazine, şüpheli mi)
        """
        thief, guard = observation.thief, observation.guard
        goal = self._to_exit if observation.has_item else self._to_treasure
        now, _ = self._threat(guard)
        moves, danger = [], 0
        for i, delta in enumerate(_DELTAS):
            target = thief.moved(delta)
            walkable = self.grid_map.is_walkable(target)
            if not walkable:
                target = thief
            if delta != (0, 0):
                closer = goal[target] < goal[thief]
                moves.append(0 if not walkable else (2 if closer else 1))
            danger |= (target in now) << i
        if guard is None:
            return (*moves, danger, 0, 0, -1, int(observation.has_item), 0)
        return (
            *moves,
            danger,
            bucket(guard.position.row - thief.row),
            bucket(guard.position.col - thief.col),
            int(guard.mode is GuardMode.INVESTIGATE),
            int(observation.has_item),
            min(guard.suspicion, 1),
        )
