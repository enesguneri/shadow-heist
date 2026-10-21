"""Shadow Heist ortamı.

API, RL dünyasının standardı olan Gymnasium'a benzer:

    observation, info = env.reset(seed=42)
    observation, reward, terminated, truncated, info = env.step(action)

Bir adımın sırası:
    1. Hırsız hareket eder (kayma olasılığıyla).
    2. Hazine / kaçış / gardiyanın üstüne basma kontrol edilir.
    3. Gardiyan algılar (görme, duyma, şüphe metresi).
    4. Gardiyan hareket eder; hırsızın bulunduğu hücreye girerse yakalar.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, NamedTuple

import numpy as np

from shadow_heist.config import EnvConfig
from shadow_heist.env.actions import ACTION_DELTAS, NUM_ACTIONS, PERPENDICULAR, Action, Position
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.guard import Guard, GuardView, Perception
from shadow_heist.env.pathfinding import Pathfinder
from shadow_heist.env.rewards import StepEvents, compute_reward
from shadow_heist.env.vision import visible_cells


class Outcome(Enum):
    """Bir bölümün nasıl bittiği."""

    ESCAPED = "escaped"  # Hazineyle çıkışa ulaştı (terminated).
    DETECTED = "detected"  # Şüphe eşiğe ulaştı, alarm verildi (terminated).
    CAUGHT = "caught"  # Gardiyanla aynı hücreye düştü (terminated).
    TIMEOUT = "timeout"  # Adım sınırına ulaştı (truncated).


@dataclass(frozen=True)
class Observation:
    """Ajanın her adımda gördüğü ham durum.

    Değişmez (frozen) ve hash'lenebilir. Sprint 3'te `state_encoder` bunu Q-tablosu
    anahtarına dönüştürecek. Haritada gardiyan yoksa `guard` alanı `None` olur.
    """

    thief: Position
    has_item: bool
    guard: GuardView | None = None


class StepResult(NamedTuple):
    """`step()` dönüş değeri. NamedTuple olduğu için Gymnasium'daki gibi açılabilir."""

    observation: Observation
    reward: float
    terminated: bool
    truncated: bool
    info: dict[str, Any]


class StealthEnv:
    """Hırsızın reaktif bir gardiyana yakalanmadan hazineyi alıp çıkışa döneceği ortam."""

    def __init__(
        self, grid_map: GridMap, config: EnvConfig | None = None, seed: int | None = None
    ) -> None:
        self.grid_map = grid_map
        self.config = config or EnvConfig()
        # Ortamdaki TÜM rastgelelik (kayma + gardiyan) bu tek üreteçten gelir.
        self.rng = np.random.default_rng(seed)
        self.pathfinder = Pathfinder(grid_map)
        self.guard: Guard | None = None
        if self.config.guard_enabled and grid_map.guard_start is not None:
            self.guard = Guard(grid_map, self.config.guard, self.pathfinder)
        self._thief = grid_map.start
        self._has_item = False
        self._steps = 0
        self._done = True  # reset() çağrılmadan step() yapılamaz.

    @property
    def steps(self) -> int:
        return self._steps

    def reset(self, seed: int | None = None) -> tuple[Observation, dict[str, Any]]:
        """Yeni bölüm başlatır. `seed` verilirse rastgele üreteç yeniden tohumlanır."""
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        self._thief = self.grid_map.start
        self._has_item = False
        self._steps = 0
        self._done = False
        if self.guard is not None:
            self.guard.reset(self.rng)
        return self._observation(), {"step": 0}

    def step(self, action: Action | int) -> StepResult:
        if self._done:
            raise RuntimeError("Bölüm bitti; step() öncesinde reset() çağrılmalı")
        if not 0 <= int(action) < NUM_ACTIONS:
            raise ValueError(f"Geçersiz eylem: {action}")
        action = Action(action)

        # 1) Hırsız hareket eder.
        executed, slipped = self._apply_slip(action)
        target = self._thief.moved(ACTION_DELTAS[executed])
        bumped_wall = not self.grid_map.is_walkable(target)
        if not bumped_wall:
            self._thief = target

        # 2) Hazine, kaçış ve gardiyanın üstüne basma.
        picked_item = not self._has_item and self._thief == self.grid_map.treasure
        if picked_item:
            self._has_item = True
        # Hırsız önce hareket ettiği için "yer değiştirme" (swap) de bu kontrole takılır.
        caught = self.guard is not None and self._thief == self.guard.position
        escaped = self._has_item and self._thief == self.grid_map.start and not caught

        # 3–4) Gardiyanın sırası (bölüm bu adımda henüz bitmediyse).
        perception = Perception()
        if self.guard is not None and not (escaped or caught):
            # Hareket eylemi (duvara çarpsa bile) ses çıkarır; beklemek sessizdir.
            made_noise = executed is not Action.WAIT
            perception = self.guard.perceive(self._thief, made_noise, self.rng)
            if not perception.alarm:
                self.guard.act(self.rng)
                caught = self.guard.position == self._thief

        self._steps += 1
        events = StepEvents(
            bumped_wall=bumped_wall,
            picked_item=picked_item,
            escaped=escaped,
            spotted=perception.spotted,
            caught=caught or perception.alarm,
        )
        reward = compute_reward(events, self.config.rewards)

        # terminated: oyunun kendi kuralıyla bitmesi (gerçek son durum).
        # truncated: dışarıdan konan süre sınırıyla kesilmesi (son durum DEĞİL).
        terminated = escaped or caught or perception.alarm
        truncated = not terminated and self._steps >= self.config.max_steps
        self._done = terminated or truncated

        info: dict[str, Any] = {
            "step": self._steps,
            "executed_action": executed,
            "slipped": slipped,
            "bumped_wall": bumped_wall,
            "picked_item": picked_item,
            "visible": perception.visible,
            "spotted": perception.spotted,
            "heard": perception.heard,
        }
        if escaped:
            info["outcome"] = Outcome.ESCAPED
        elif caught:
            info["outcome"] = Outcome.CAUGHT
        elif perception.alarm:
            info["outcome"] = Outcome.DETECTED
        elif truncated:
            info["outcome"] = Outcome.TIMEOUT
        return StepResult(self._observation(), reward, terminated, truncated, info)

    def guard_visible_cells(self) -> set[Position]:
        """Gardiyanın şu an görebildiği hücreler (görselleştirme için)."""
        if self.guard is None:
            return set()
        return visible_cells(
            self.grid_map, self.guard.position, self.guard.facing, self.config.guard
        )

    def render_ascii(self) -> str:
        """Hata ayıklama görünümü: '@' hırsız, '^>v<' gardiyan ve baktığı yön, ':' görüş alanı."""
        cone = self.guard_visible_cells()
        lines = []
        for r, row in enumerate(self.grid_map.tiles):
            chars = []
            for c, tile in enumerate(row):
                pos = Position(r, c)
                if self.guard is not None and pos == self.guard.position:
                    chars.append(self.guard.facing.arrow)
                elif pos == self._thief:
                    chars.append("@")
                elif pos == self.grid_map.start:
                    chars.append("E")
                elif pos == self.grid_map.treasure and not self._has_item:
                    chars.append("T")
                elif pos in cone:
                    chars.append(":")
                else:
                    chars.append(tile.value)
            lines.append("".join(chars))
        return "\n".join(lines)

    def _apply_slip(self, action: Action) -> tuple[Action, bool]:
        """Stokastik geçiş: hareket `slip_prob` olasılıkla dik bir yöne sapar."""
        if action is Action.WAIT:
            return action, False
        if self.rng.random() < self.config.slip_prob:
            sideways = PERPENDICULAR[action]
            return sideways[int(self.rng.integers(len(sideways)))], True
        return action, False

    def _observation(self) -> Observation:
        guard = self.guard.view() if self.guard is not None else None
        return Observation(thief=self._thief, has_item=self._has_item, guard=guard)
