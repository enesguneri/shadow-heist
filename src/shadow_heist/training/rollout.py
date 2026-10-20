"""Bir ajanı ortamda bir bölüm boyunca oynatma."""

from dataclasses import dataclass

from shadow_heist.agents.base_agent import Agent
from shadow_heist.env.stealth_env import Outcome, StealthEnv


@dataclass(frozen=True)
class EpisodeResult:
    """Bir bölümün özeti."""

    total_reward: float
    steps: int
    outcome: Outcome
    picked_item: bool


def run_episode(env: StealthEnv, agent: Agent, seed: int | None = None) -> EpisodeResult:
    """Ortamı sıfırlar ve bölüm bitene kadar ajanın eylemlerini uygular."""
    observation, _ = env.reset(seed=seed)
    total_reward = 0.0
    while True:
        observation, reward, terminated, truncated, info = env.step(agent.act(observation))
        total_reward += reward
        if terminated or truncated:
            return EpisodeResult(
                total_reward=total_reward,
                steps=info["step"],
                outcome=info["outcome"],
                picked_item=observation.has_item,
            )
