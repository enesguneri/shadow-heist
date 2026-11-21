"""Q-Learning eğitim döngüsü."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.actions import Action
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.state_encoder import encode
from shadow_heist.env.stealth_env import Observation, Outcome, StealthEnv, StepResult

if TYPE_CHECKING:
    from shadow_heist.training.checkpoints import CheckpointStore


@dataclass(frozen=True)
class EpisodeRecord:
    """Eğitim sırasında bir bölümün özeti."""

    episode: int
    total_reward: float
    steps: int
    outcome: Outcome
    picked_item: bool
    epsilon: float


@dataclass(frozen=True)
class StepTrace:
    """Eğitimdeki tek bir adım: ajan neyi görüp neyi seçti, ortam ne döndürdü."""

    observation: Observation
    action: Action
    explored: bool  # Eylem ε-dalından (rastgele) mı seçildi?
    q_values: np.ndarray  # Güncellemeden ÖNCEKİ Q(s, ·)
    result: StepResult


def make_run(
    grid_map: GridMap, env_config: EnvConfig, config: TrainConfig
) -> tuple[StealthEnv, QLearningAgent]:
    """Bir eğitim çalışmasının ortamını ve ajanını tohumlarıyla birlikte oluşturur.

    Eğitim ve yeniden simülasyon (replay) aynı fonksiyonu kullanır; böylece ikisi de
    aynı başlangıç koşullarından başlar.
    """
    env = StealthEnv(grid_map, env_config, seed=config.seed)
    agent = QLearningAgent(alpha=config.alpha, gamma=config.gamma, seed=config.seed + 1)
    return env, agent


def epsilon_at(episode: int, config: TrainConfig) -> float:
    """Üstel azalma: ε, eğitimin `epsilon_decay_fraction` kadarında başlangıçtan sona iner.

    ε(k) = ε_baş · (ε_son / ε_baş)^(k / K)   (k ≤ K için), sonrasında ε_son.
    """
    decay_episodes = max(1, int(config.episodes * config.epsilon_decay_fraction))
    progress = min(episode / decay_episodes, 1.0)
    ratio = config.epsilon_end / config.epsilon_start
    return config.epsilon_start * ratio**progress


def run_training_episode(
    env: StealthEnv,
    agent: QLearningAgent,
    episode: int,
    config: TrainConfig,
    on_step: Callable[[StepTrace], None] | None = None,
) -> EpisodeRecord:
    """Tek bir eğitim bölümü: oyna ve her adımda öğren."""
    agent.epsilon = epsilon_at(episode, config)
    observation, _ = env.reset()
    total_reward = 0.0
    while True:
        action = agent.act(observation)
        explored = agent.last_action_explored
        q_before = agent.q_values(encode(observation)).copy() if on_step else None
        result = env.step(action)
        # Zaman aşımında terminated=False olduğu için gelecek değer korunur.
        agent.learn(observation, action, result.reward, result.observation, result.terminated)
        if on_step is not None:
            on_step(StepTrace(observation, action, explored, q_before, result))
        total_reward += result.reward
        observation = result.observation
        if result.terminated or result.truncated:
            return EpisodeRecord(
                episode=episode,
                total_reward=total_reward,
                steps=result.info["step"],
                outcome=result.info["outcome"],
                picked_item=observation.has_item,
                epsilon=agent.epsilon,
            )


def train(
    env: StealthEnv,
    agent: QLearningAgent,
    config: TrainConfig,
    on_episode: Callable[[EpisodeRecord], None] | None = None,
    checkpoints: "CheckpointStore | None" = None,
) -> list[EpisodeRecord]:
    """Ajanı `config.episodes` bölüm boyunca eğitir ve her bölümün özetini döndürür."""
    history: list[EpisodeRecord] = []
    for episode in range(config.episodes):
        if checkpoints is not None:
            checkpoints.maybe_save(episode, agent, env)
        record = run_training_episode(env, agent, episode, config)
        history.append(record)
        if on_episode is not None:
            on_episode(record)
    return history
