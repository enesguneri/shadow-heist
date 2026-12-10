"""Çok haritalı eğitim: ajan her bölümde başka bir rastgele müzede oynar (Sprint 6).

Tek haritada eğitilen ajan o haritayı ezberler. Burada harita her bölümde değiştiği için ezber işe
yaramaz; ajan "her müzede geçerli" bir davranış öğrenmek zorunda kalır. Başarı, eğitimde hiç
kullanılmamış haritalarda ölçülür.
"""

from collections.abc import Callable, Iterable

import numpy as np

from shadow_heist.agents.base_agent import Agent
from shadow_heist.agents.dqn_agent import DQNAgent
from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import DQNConfig, EnvConfig
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.map_knowledge import MapKnowledge
from shadow_heist.env.stealth_env import Observation, StealthEnv, StepResult
from shadow_heist.experiments.scale_maps import generate
from shadow_heist.training.evaluator import EvaluationReport, evaluate

TRAIN_MAPS = range(1000, 1100)
TEST_MAPS = range(0, 20)  # Eğitimde hiç kullanılmaz.

OnProgress = Callable[[int], None]  # atılan adım sayısıyla, belirli aralıklarla çağrılır


def museum(size: int, number: int) -> GridMap:
    """Rastgele müze; aynı (boyut, numara) her zaman aynı haritayı verir."""
    return GridMap.from_string(generate(size, number), name=f"museum_{size}_{number}")


class World:
    """Bir harita: ortamı ve ajanın o harita hakkında bildikleri."""

    def __init__(self, grid_map: GridMap, seed: int = 0) -> None:
        self.env = StealthEnv(grid_map, EnvConfig(), seed=seed)
        self.knowledge = MapKnowledge(grid_map, self.env.config.guard)


def worlds(size: int, numbers: Iterable[int], seed: int = 0) -> list[World]:
    return [World(museum(size, n), seed=seed * 10_000 + n) for n in numbers]


def shaped_reward(
    knowledge: MapKnowledge, before: Observation, result: StepResult, gamma: float
) -> float:
    """Ödül + γ·Φ(s') − Φ(s); Φ(s) = −(görevin bitmesine kalan yol). Son durumda Φ = 0.

    Hedefe yaklaşan adıma küçük bir ek ödül verir. Potansiyel farkı biçiminde olduğu için en iyi
    politikayı değiştirmez (Ng, Harada & Russell, 1999); yalnızca onu bulmayı hızlandırır.
    """
    after = 0.0 if result.terminated else -knowledge.remaining_path(result.observation)
    return result.reward + gamma * after + knowledge.remaining_path(before)


def linear_epsilon(step: int, steps: int, config: DQNConfig) -> float:
    """ε, adımların `epsilon_decay_fraction` kadarı boyunca doğrusal azalır."""
    progress = min(step / (steps * config.epsilon_decay_fraction), 1.0)
    return config.epsilon_start + progress * (config.epsilon_end - config.epsilon_start)


def _train(
    agent: Agent,
    pool: list[World],
    config: DQNConfig,
    episode: Callable[[World, int], int],
    on_progress: OnProgress | None,
    progress_every: int,
) -> None:
    """Adım bütçesi bitene kadar rastgele haritalarda bölüm oynatır."""
    rng = np.random.default_rng(config.seed + 77)  # harita seçimi
    step, next_report = 0, progress_every
    while step < config.steps:
        step = episode(pool[rng.integers(len(pool))], step)
        if on_progress is not None and step >= next_report:
            on_progress(step)
            next_report += progress_every


def train_dqn(
    config: DQNConfig,
    pool: list[World],
    on_progress: Callable[[DQNAgent, int], None] | None = None,
    progress_every: int = 50_000,
) -> DQNAgent:
    agent = DQNAgent(config)

    def episode(world: World, step: int) -> int:
        agent.enter(world.knowledge)
        observation, _ = world.env.reset()
        state = world.knowledge.features(observation)
        while True:
            agent.epsilon = linear_epsilon(step, config.steps, config)
            action = agent.choose(state)
            result = world.env.step(action)
            step += 1
            next_state = world.knowledge.features(result.observation)
            reward = shaped_reward(world.knowledge, observation, result, config.gamma)
            agent.learn(state, action, reward, next_state, result.terminated)
            observation, state = result.observation, next_state
            if result.terminated or result.truncated:
                return step

    report = None if on_progress is None else (lambda step: on_progress(agent, step))
    _train(agent, pool, config, episode, report, progress_every)
    agent.epsilon = 0.0
    return agent


def train_relative_table(
    config: DQNConfig,
    pool: list[World],
    alpha: float = 0.1,
    on_progress: Callable[[QLearningAgent, int], None] | None = None,
    progress_every: int = 50_000,
) -> QLearningAgent:
    """Aynı haritalar, aynı ödüller ve aynı ε takvimi; ama sinir ağı yerine tablo."""
    agent = QLearningAgent(alpha=alpha, gamma=config.gamma, seed=config.seed + 1)

    def episode(world: World, step: int) -> int:
        enter(agent, world.knowledge)
        observation, _ = world.env.reset()
        while True:
            agent.epsilon = linear_epsilon(step, config.steps, config)
            action = agent.act(observation)
            result = world.env.step(action)
            step += 1
            reward = shaped_reward(world.knowledge, observation, result, config.gamma)
            agent.learn(observation, action, reward, result.observation, result.terminated)
            observation = result.observation
            if result.terminated or result.truncated:
                return step

    report = None if on_progress is None else (lambda step: on_progress(agent, step))
    _train(agent, pool, config, episode, report, progress_every)
    agent.epsilon = 0.0
    return agent


def enter(agent: Agent, knowledge: MapKnowledge) -> None:
    """Haritadan bağımsız ajanı bir haritaya sokar."""
    if isinstance(agent, DQNAgent):
        agent.enter(knowledge)
    elif isinstance(agent, QLearningAgent):
        agent.encoder = knowledge.relative_key


def evaluate_everywhere(
    agent: Agent, pool: list[World], episodes: int, relative: bool = True
) -> list[EvaluationReport]:
    """Her haritada ayrı değerlendirme. `relative=False`: ajan kendi (mutlak) bakışını korur."""
    reports = []
    for world in pool:
        if relative:
            enter(agent, world.knowledge)
        reports.append(evaluate(world.env, agent, episodes=episodes))
    return reports


def mean_success(reports: list[EvaluationReport]) -> float:
    return float(np.mean([r.success_rate for r in reports]))
