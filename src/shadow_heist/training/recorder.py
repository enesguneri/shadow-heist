"""Bir eğitim bölümünü adım adım kaydeder.

Kayıt, arayüzün (Phase 5) bir bölümü oynatırken ihtiyaç duyacağı her şeyi içerir: konumlar,
gardiyanın görüş alanı, seçilen eylem, bu eylemin keşif mi sömürü mü olduğu ve ajanın o andaki
Q-değerleri. Görüş alanı gözlemden yeniden hesaplanır; böylece kayıt ortama bağlı kalmaz.
"""

from dataclasses import dataclass

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import GuardConfig, TrainConfig
from shadow_heist.env.actions import Action, Position
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.guard import GuardView
from shadow_heist.env.stealth_env import Observation, StealthEnv
from shadow_heist.env.vision import visible_cells
from shadow_heist.training.trainer import EpisodeRecord, StepTrace, run_training_episode


@dataclass(frozen=True)
class Frame:
    """Bölümün bir anı. `step = 0` başlangıç durumudur ve eylem içermez."""

    step: int
    thief: Position
    has_item: bool
    guard: GuardView | None
    vision: tuple[Position, ...]  # Gardiyanın bu anda görebildiği hücreler
    action: Action | None = None  # Bu ana gelmek için seçilen eylem
    executed_action: Action | None = None  # Kayma olduysa gerçekten yapılan eylem
    explored: bool = False
    q_values: tuple[float, ...] = ()  # Eylem seçilirken ajanın gördüğü Q(s, ·)
    reward: float = 0.0
    total_reward: float = 0.0
    slipped: bool = False
    spotted: bool = False
    heard: bool = False


@dataclass(frozen=True)
class RecordedEpisode:
    record: EpisodeRecord
    frames: tuple[Frame, ...]


def _vision(grid: GridMap, observation: Observation, config: GuardConfig) -> tuple[Position, ...]:
    if observation.guard is None:
        return ()
    cells = visible_cells(grid, observation.guard.position, observation.guard.facing, config)
    return tuple(sorted(cells))


class _FrameCollector:
    def __init__(self, env: StealthEnv) -> None:
        self.env = env
        self.frames: list[Frame] = []
        self.total = 0.0

    def __call__(self, trace: StepTrace) -> None:
        grid, guard_config = self.env.grid_map, self.env.config.guard
        if not self.frames:
            start = trace.observation
            self.frames.append(
                Frame(
                    0, start.thief, start.has_item, start.guard, _vision(grid, start, guard_config)
                )
            )
        result = trace.result
        after = result.observation
        self.total += result.reward
        self.frames.append(
            Frame(
                step=result.info["step"],
                thief=after.thief,
                has_item=after.has_item,
                guard=after.guard,
                vision=_vision(grid, after, guard_config),
                action=trace.action,
                executed_action=result.info["executed_action"],
                explored=trace.explored,
                q_values=tuple(float(v) for v in trace.q_values),
                reward=result.reward,
                total_reward=self.total,
                slipped=result.info["slipped"],
                spotted=result.info.get("spotted", False),
                heard=result.info.get("heard", False),
            )
        )


def record_episode(
    env: StealthEnv, agent: QLearningAgent, episode: int, config: TrainConfig
) -> RecordedEpisode:
    """Bir eğitim bölümünü (öğrenme dahil) oynatır ve her adımını kaydeder."""
    collector = _FrameCollector(env)
    record = run_training_episode(env, agent, episode, config, on_step=collector)
    return RecordedEpisode(record=record, frames=tuple(collector.frames))
