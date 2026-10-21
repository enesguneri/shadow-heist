"""Gardiyanın yol bulması için önbellekli BFS.

Gardiyan her adımda "hedefime giden en kısa yoldaki bir sonraki hücre hangisi?" sorusunu sorar.
Eğitimde milyonlarca adım atılacağı için her adımda yeniden BFS yapmak yavaş olur. Bunun yerine
her hedef için bir kez **hedeften geriye** BFS yapılır ve mesafe haritası saklanır. Sonraki
sorgular sabit zamanda (komşulara bakarak) cevaplanır.

Not: Bu yalnızca gardiyanın (elle yazılmış, öğrenmeyen) davranışı içindir. Hırsız yol bulma
algoritması kullanmaz; yolu Q-Learning ile kendisi öğrenir.
"""

from collections import deque

from shadow_heist.env.actions import DIRECTION_DELTAS, Position
from shadow_heist.env.grid_map import GridMap


class Pathfinder:
    def __init__(self, grid_map: GridMap) -> None:
        self.grid_map = grid_map
        self._distance_maps: dict[Position, dict[Position, int]] = {}

    def neighbors(self, pos: Position) -> list[Position]:
        """Yürünebilir dört komşu (sabit sırada: K, D, G, B)."""
        candidates = (pos.moved(delta) for delta in DIRECTION_DELTAS.values())
        return [p for p in candidates if self.grid_map.is_walkable(p)]

    def distances_to(self, target: Position) -> dict[Position, int]:
        if target not in self._distance_maps:
            distances = {target: 0}
            queue = deque([target])
            while queue:
                current = queue.popleft()
                for nxt in self.neighbors(current):
                    if nxt not in distances:
                        distances[nxt] = distances[current] + 1
                        queue.append(nxt)
            self._distance_maps[target] = distances
        return self._distance_maps[target]

    def next_step(self, source: Position, target: Position) -> Position:
        """En kısa yoldaki bir sonraki hücre. Hedefteyse ya da ulaşılamıyorsa yerinde kalır."""
        distances = self.distances_to(target)
        if source == target or source not in distances:
            return source
        return min(self.neighbors(source), key=lambda p: distances.get(p, 1_000_000))
