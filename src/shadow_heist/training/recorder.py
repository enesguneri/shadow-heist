"""Bir eğitim bölümünü adım adım kaydeder.

Kayıt, arayüzün (Phase 5) bir bölümü oynatırken ihtiyaç duyacağı her şeyi içerir: konumlar,
gardiyanın görüş alanı, seçilen eylem, bu eylemin keşif mi sömürü mü olduğu ve ajanın o andaki
Q-değerleri. Görüş alanı gözlemden yeniden hesaplanır; böylece kayıt ortama bağlı kalmaz.
"""

from dataclasses import dataclass

import numpy as np

from shadow_heist.agents.base_agent import Agent
from shadow_heist.agents.dqn_agent import DQNAgent
from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import GuardConfig, TrainConfig
from shadow_heist.env.actions import NUM_ACTIONS, Action, Position
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.guard import GuardView
from shadow_heist.env.state_encoder import encode
from shadow_heist.env.stealth_env import Observation, Outcome, StealthEnv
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


# ------------------------------------------------ öğrenmeden oynatma (Sprint 4a-2)
@dataclass(frozen=True)
class RecordedPlay:
    """Öğrenme olmadan (ε = 0) oynanmış bir bölüm: Trained agent modu için."""

    outcome: Outcome
    total_reward: float
    steps: int
    picked_item: bool
    frames: tuple[Frame, ...]


class FrameRecorder:
    """Adım adım ilerleyen bir oyunun karelerini tutar (ajan da insan da bunu kullanır)."""

    def __init__(self, env: StealthEnv, observation: Observation) -> None:
        self._collector = _FrameCollector(env)
        self._start = observation
        self.observation = observation
        self.done = False
        self.outcome: Outcome | None = None

    @property
    def frames(self) -> tuple[Frame, ...]:
        if not self._collector.frames:
            # Henüz hamle yok: yalnızca başlangıç karesi.
            env = self._collector.env
            start = self._start
            vision = _vision(env.grid_map, start, env.config.guard)
            return (Frame(0, start.thief, start.has_item, start.guard, vision),)
        return tuple(self._collector.frames)

    @property
    def total_reward(self) -> float:
        return self._collector.total

    def step(self, action: Action, q_values: np.ndarray) -> Frame:
        """Eylemi uygular, yeni kareyi kaydedip döndürür."""
        if self.done:
            raise RuntimeError("Bölüm bitti; yeni hamle yapılamaz")
        result = self._collector.env.step(action)
        self._collector(StepTrace(self.observation, action, False, q_values, result))
        self.observation = result.observation
        if result.terminated or result.truncated:
            self.done = True
            self.outcome = result.info["outcome"]
        return self._collector.frames[-1]


def known_q_values(agent: QLearningAgent, observation: Observation) -> np.ndarray | None:
    """Ajanın bu durum için öğrendiği Q-değerleri; durum hiç görülmediyse None.

    `agent.q_values` görülmemiş durum için tabloya sıfır satırı ekler; burada tablo değiştirilmez.
    """
    return agent.q_table.get(encode(observation))


def record_play(env: StealthEnv, agent: Agent, seed: int) -> RecordedPlay:
    """Ajanı keşif kapalıyken `seed` tohumlu bir bölümde oynatır ve her adımı kaydeder.

    Q-learning ve DQN'de karelere ajanın baktığı Q-değerleri de yazılır; diğerlerinde boş kalır.
    """
    observation, _ = env.reset(seed=seed)
    recorder = FrameRecorder(env, observation)
    with agent.evaluation():
        while not recorder.done:
            q_values = np.empty(0)
            if isinstance(agent, QLearningAgent):
                known = known_q_values(agent, recorder.observation)
                q_values = known if known is not None else np.zeros(NUM_ACTIONS)
            elif isinstance(agent, DQNAgent):
                # Ağ, ölçeklenmiş ödüllerle öğrenir; ekranda oyunun ödül birimiyle gösterilir.
                q_values = agent.q_values(recorder.observation) * agent.config.reward_scale
            recorder.step(agent.act(recorder.observation), q_values)
    frames = recorder.frames
    assert recorder.outcome is not None
    return RecordedPlay(
        outcome=recorder.outcome,
        total_reward=recorder.total_reward,
        steps=frames[-1].step,
        picked_item=frames[-1].has_item,
        frames=frames,
    )
