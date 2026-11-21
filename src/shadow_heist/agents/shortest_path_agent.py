"""Gardiyanı yok sayıp en kısa yoldan giden karşılaştırma ajanı (baseline).

Öğrenmez; haritayı bilerek BFS ile yol bulur. Yalnızca karşılaştırma içindir:
öğrenen ajanın başarısının ne kadarının yol bulmaktan, ne kadarının gizlilikten
geldiğini gösterir.
"""

from shadow_heist.agents.base_agent import Agent
from shadow_heist.env.actions import ACTION_DELTAS, Action
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.pathfinding import Pathfinder
from shadow_heist.env.stealth_env import Observation

_DELTA_TO_ACTION = {delta: action for action, delta in ACTION_DELTAS.items()}


class ShortestPathAgent(Agent):
    name = "shortest-path"

    def __init__(self, grid_map: GridMap) -> None:
        self.grid_map = grid_map
        self.pathfinder = Pathfinder(grid_map)

    def act(self, observation: Observation) -> Action:
        goal = self.grid_map.start if observation.has_item else self.grid_map.treasure
        here = observation.thief
        nxt = self.pathfinder.next_step(here, goal)
        # Her adımda yeniden hesaplanır; böylece kayma sonrası rota kendiliğinden düzelir.
        return _DELTA_TO_ACTION[(nxt.row - here.row, nxt.col - here.col)]
