"""Bir ajanı keşif kapalıyken çok sayıda bölümde ölçer."""

from collections import Counter
from dataclasses import dataclass

from shadow_heist.agents.base_agent import Agent
from shadow_heist.env.stealth_env import Outcome, StealthEnv
from shadow_heist.training.rollout import run_episode

EVAL_SEED = 10_000  # Değerlendirme bölümlerinin ilk tohumu (eğitim tohumlarından ayrı)


@dataclass(frozen=True)
class EvaluationReport:
    agent: str
    episodes: int
    success_rate: float  # Hazineyle kaçış
    detection_rate: float  # Alarm + yakalanma
    timeout_rate: float
    treasure_rate: float  # Hazineyi en azından alma
    mean_return: float
    mean_steps: float

    def summary(self) -> str:
        return (
            f"{self.agent:<14} başarı {self.success_rate:6.1%} | tespit {self.detection_rate:6.1%}"
            f" | zaman aşımı {self.timeout_rate:6.1%} | hazine {self.treasure_rate:6.1%}"
            f" | getiri {self.mean_return:8.1f} | adım {self.mean_steps:6.1f}"
        )


def evaluate(
    env: StealthEnv, agent: Agent, episodes: int = 1000, seed: int = EVAL_SEED
) -> EvaluationReport:
    """Her bölüm farklı ama tekrarlanabilir bir tohumla (seed + i) başlatılır."""
    with agent.evaluation():
        results = [run_episode(env, agent, seed=seed + i) for i in range(episodes)]
    outcomes = Counter(r.outcome for r in results)
    n = len(results)
    return EvaluationReport(
        agent=agent.name,
        episodes=n,
        success_rate=outcomes[Outcome.ESCAPED] / n,
        detection_rate=(outcomes[Outcome.DETECTED] + outcomes[Outcome.CAUGHT]) / n,
        timeout_rate=outcomes[Outcome.TIMEOUT] / n,
        treasure_rate=sum(r.picked_item for r in results) / n,
        mean_return=sum(r.total_reward for r in results) / n,
        mean_steps=sum(r.steps for r in results) / n,
    )
