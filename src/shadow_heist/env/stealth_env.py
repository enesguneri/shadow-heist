"""Shadow Heist ortamı.

API, RL dünyasının standardı olan Gymnasium'a benzer:

    observation, info = env.reset(seed=42)
    observation, reward, terminated, truncated, info = env.step(action)

Sprint 1 kapsamı: harita, hareket, kayma (slip), hazine, kaçış ve zaman aşımı.
Gardiyan Sprint 2'de eklenecek.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, NamedTuple

import numpy as np

from shadow_heist.config import EnvConfig
from shadow_heist.env.actions import ACTION_DELTAS, NUM_ACTIONS, PERPENDICULAR, Action, Position
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.rewards import StepEvents, compute_reward


class Outcome(Enum):
    """Bir bölümün nasıl bittiği."""

    ESCAPED = "escaped"  # Hazineyle çıkışa ulaştı (terminated).
    TIMEOUT = "timeout"  # Adım sınırına ulaştı (truncated).


@dataclass(frozen=True)
class Observation:
    """Ajanın her adımda gördüğü ham durum.

    Değişmez (frozen) ve hash'lenebilir. Sprint 3'te `state_encoder` bunu Q-tablosu
    anahtarına dönüştürecek.
    """

    thief: Position
    has_item: bool


class StepResult(NamedTuple):
    """`step()` dönüş değeri. NamedTuple olduğu için Gymnasium'daki gibi açılabilir."""

    observation: Observation
    reward: float
    terminated: bool
    truncated: bool
    info: dict[str, Any]


class StealthEnv:
    """Hırsızın hazineyi alıp çıkışa döneceği ızgara ortamı."""

    def __init__(
        self, grid_map: GridMap, config: EnvConfig | None = None, seed: int | None = None
    ) -> None:
        self.grid_map = grid_map
        self.config = config or EnvConfig()
        # Ortamdaki TÜM rastgelelik bu tek üreteçten gelir. Aynı seed → aynı zar atışları.
        self.rng = np.random.default_rng(seed)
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
        return self._observation(), {"step": 0}

    def step(self, action: Action | int) -> StepResult:
        if self._done:
            raise RuntimeError("Bölüm bitti; step() öncesinde reset() çağrılmalı")
        if not 0 <= int(action) < NUM_ACTIONS:
            raise ValueError(f"Geçersiz eylem: {action}")
        action = Action(action)

        executed, slipped = self._apply_slip(action)
        target = self._thief.moved(ACTION_DELTAS[executed])
        bumped_wall = not self.grid_map.is_walkable(target)
        if not bumped_wall:
            self._thief = target

        picked_item = not self._has_item and self._thief == self.grid_map.treasure
        if picked_item:
            self._has_item = True
        escaped = self._has_item and self._thief == self.grid_map.start

        self._steps += 1
        events = StepEvents(bumped_wall=bumped_wall, picked_item=picked_item, escaped=escaped)
        reward = compute_reward(events, self.config.rewards)

        # terminated: oyunun kendi kuralıyla bitmesi (gerçek son durum).
        # truncated: dışarıdan konan süre sınırıyla kesilmesi (son durum DEĞİL).
        terminated = escaped
        truncated = not terminated and self._steps >= self.config.max_steps
        self._done = terminated or truncated

        info: dict[str, Any] = {
            "step": self._steps,
            "executed_action": executed,
            "slipped": slipped,
            "bumped_wall": bumped_wall,
            "picked_item": picked_item,
        }
        if terminated:
            info["outcome"] = Outcome.ESCAPED
        elif truncated:
            info["outcome"] = Outcome.TIMEOUT
        return StepResult(self._observation(), reward, terminated, truncated, info)

    def render_ascii(self) -> str:
        """Hata ayıklama için metin görünümü. Hırsız '@' ile gösterilir."""
        lines = []
        for r, row in enumerate(self.grid_map.tiles):
            chars = []
            for c, tile in enumerate(row):
                pos = Position(r, c)
                if pos == self._thief:
                    chars.append("@")
                elif pos == self.grid_map.start:
                    chars.append("E")
                elif pos == self.grid_map.treasure and not self._has_item:
                    chars.append("T")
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
        return Observation(thief=self._thief, has_item=self._has_item)
