"""Reaktif ve stokastik güvenlik görevlisi (Sonlu Durum Makinesi — FSM).

Gardiyan öğrenmez; ortamın bir parçasıdır. Davranışı elle yazılmış kurallardan oluşur ama bu
kuralların çoğu olasılıksaldır, bu yüzden aynı durumda her seferinde aynı şeyi yapmaz.

Durumlar:
    PATROL       Devriye noktaları arasında dolaşır; ara sıra durup etrafa bakar ya da sapar.
    INVESTIGATE  Hırsızı gördü ya da duydu: son bilinen konuma gider, orada etrafa bakar,
                 bir şey bulamazsa devriyeye döner.

Şüphe metresi her görülmede 1 artar; `alarm_threshold` değerine ulaşırsa alarm verilir
(ortam bölümü "tespit edildi" ile bitirir). Uzun süre bir şey görmezse yavaşça azalır.
"""

from dataclasses import dataclass
from enum import Enum

import numpy as np

from shadow_heist.config import GuardConfig
from shadow_heist.env.actions import Direction, Position
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.pathfinding import Pathfinder
from shadow_heist.env.vision import can_see, detection_probability


class GuardMode(Enum):
    PATROL = "patrol"
    INVESTIGATE = "investigate"


@dataclass(frozen=True)
class GuardView:
    """Gardiyanın dışarıdan görünen anlık durumu (gözlemin bir parçası)."""

    position: Position
    facing: Direction
    mode: GuardMode
    suspicion: int


@dataclass(frozen=True)
class Perception:
    """Gardiyanın bir adımdaki algısının sonucu."""

    visible: bool = False  # Hırsız görüş alanındaydı (fark edilsin ya da edilmesin).
    spotted: bool = False  # Hırsız fark edildi (şüphe arttı).
    heard: bool = False  # Hırsızın sesi duyuldu.
    alarm: bool = False  # Şüphe eşiğe ulaştı.


class Guard:
    def __init__(self, grid_map: GridMap, config: GuardConfig, pathfinder: Pathfinder) -> None:
        if grid_map.guard_start is None:
            raise ValueError(f"{grid_map.name}: haritada gardiyan ('G') yok")
        self.grid_map = grid_map
        self.config = config
        self.pathfinder = pathfinder
        self.reset(np.random.default_rng(0))

    def reset(self, rng: np.random.Generator) -> None:
        """Başlangıç koşulları da rastgeledir: bakış yönü ve ilk hedeflenen devriye noktası."""
        self.position = self.grid_map.guard_start
        self.facing = Direction(int(rng.integers(len(Direction))))
        waypoint_count = len(self.grid_map.waypoints)
        self.waypoint_index = int(rng.integers(waypoint_count)) if waypoint_count else 0
        self.mode = GuardMode.PATROL
        self.suspicion = 0
        self.target: Position | None = None
        self.linger = 0
        self._calm_steps = 0

    def view(self) -> GuardView:
        return GuardView(self.position, self.facing, self.mode, self.suspicion)

    # ------------------------------------------------------------------ algı
    def perceive(
        self, thief: Position, thief_made_noise: bool, rng: np.random.Generator
    ) -> Perception:
        """Hırsızı görmeye ve duymaya çalışır; FSM durumunu buna göre günceller."""
        visible = can_see(self.grid_map, self.position, self.facing, thief, self.config)
        spotted = visible and rng.random() < detection_probability(
            self.grid_map, self.position, thief, self.config
        )
        if spotted:
            self.suspicion += 1
            self._calm_steps = 0
            self._start_investigation(thief)
            alarm = self.suspicion >= self.config.alarm_threshold
            return Perception(visible=True, spotted=True, alarm=alarm)

        heard = (
            thief_made_noise
            and self.position.manhattan(thief) <= self.config.hearing_radius
            and rng.random() < self.config.hearing_prob
        )
        if heard:
            self._start_investigation(thief)

        self._calm_steps += 1
        if self.suspicion > 0 and self._calm_steps >= self.config.suspicion_decay_steps:
            self.suspicion -= 1
            self._calm_steps = 0
        return Perception(visible=visible, heard=heard)

    def _start_investigation(self, location: Position) -> None:
        self.mode = GuardMode.INVESTIGATE
        self.target = location
        self.linger = self.config.investigate_linger
        self._turn_toward(location)

    # --------------------------------------------------------------- hareket
    def act(self, rng: np.random.Generator) -> None:
        """Gardiyanın bu adımdaki hareketi."""
        if self.mode is GuardMode.INVESTIGATE:
            self._investigate(rng)
        else:
            self._patrol(rng)

    def _investigate(self, rng: np.random.Generator) -> None:
        if self.position != self.target:
            self._move_to(self.pathfinder.next_step(self.position, self.target))
        elif self.linger > 0:
            self.linger -= 1
            self._look_around(rng)
        else:
            # Bir şey bulamadı: devriyeye kaldığı yerden devam eder.
            self.mode = GuardMode.PATROL
            self.target = None

    def _patrol(self, rng: np.random.Generator) -> None:
        roll = rng.random()
        if roll < self.config.pause_prob or not self.grid_map.waypoints:
            self._look_around(rng)
        elif roll < self.config.pause_prob + self.config.wander_prob:
            options = self.pathfinder.neighbors(self.position)
            if options:
                self._move_to(options[int(rng.integers(len(options)))])
        else:
            waypoint = self.grid_map.waypoints[self.waypoint_index]
            if self.position == waypoint:
                self.waypoint_index = (self.waypoint_index + 1) % len(self.grid_map.waypoints)
                waypoint = self.grid_map.waypoints[self.waypoint_index]
            self._move_to(self.pathfinder.next_step(self.position, waypoint))

    def _look_around(self, rng: np.random.Generator) -> None:
        self.facing = Direction(int(rng.integers(len(Direction))))

    def _move_to(self, cell: Position) -> None:
        # Gardiyan her zaman yürüdüğü yöne bakar.
        self._turn_toward(cell)
        self.position = cell

    def _turn_toward(self, cell: Position) -> None:
        # Dikkat: `toward(...) or self.facing` yazılamaz. NORTH'un değeri 0 olduğu için
        # IntEnum'da "yanlış" (falsy) sayılır ve gardiyan kuzeye hiç dönemezdi.
        direction = Direction.toward(self.position, cell)
        if direction is not None:
            self.facing = direction
