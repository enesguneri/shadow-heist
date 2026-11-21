"""Q-Learning eğitim döngüsü."""

from collections.abc import Callable
from dataclasses import dataclass

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import TrainConfig
from shadow_heist.env.stealth_env import Outcome, StealthEnv


@dataclass(frozen=True)
class EpisodeRecord:
    """Eğitim sırasında bir bölümün özeti."""

    episode: int
    total_reward: float
    steps: int
    outcome: Outcome
    picked_item: bool
    epsilon: float


def epsilon_at(episode: int, config: TrainConfig) -> float:
    """Üstel azalma: ε, eğitimin `epsilon_decay_fraction` kadarında başlangıçtan sona iner.

    ε(k) = ε_baş · (ε_son / ε_baş)^(k / K)   (k ≤ K için), sonrasında ε_son.
    """
    decay_episodes = max(1, int(config.episodes * config.epsilon_decay_fraction))
    progress = min(episode / decay_episodes, 1.0)
    ratio = config.epsilon_end / config.epsilon_start
    return config.epsilon_start * ratio**progress


def train(
    env: StealthEnv,
    agent: QLearningAgent,
    config: TrainConfig,
    on_episode: Callable[[EpisodeRecord], None] | None = None,
) -> list[EpisodeRecord]:
    """Ajanı `config.episodes` bölüm boyunca eğitir ve her bölümün özetini döndürür."""
    history: list[EpisodeRecord] = []
    for episode in range(config.episodes):
        agent.epsilon = epsilon_at(episode, config)
        observation, _ = env.reset()
        total_reward = 0.0
        while True:
            action = agent.act(observation)
            next_observation, reward, terminated, truncated, info = env.step(action)
            # Zaman aşımında terminated=False olduğu için gelecek değer korunur.
            agent.learn(observation, action, reward, next_observation, terminated)
            total_reward += reward
            observation = next_observation
            if terminated or truncated:
                break
        record = EpisodeRecord(
            episode=episode,
            total_reward=total_reward,
            steps=info["step"],
            outcome=info["outcome"],
            picked_item=observation.has_item,
            epsilon=agent.epsilon,
        )
        history.append(record)
        if on_episode is not None:
            on_episode(record)
    return history
