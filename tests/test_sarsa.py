"""Sprint 5a: SARSA güncellemesi, SARSA bölümü ve kovasız durum kodlaması."""

import numpy as np
import pytest

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.agents.sarsa_agent import SarsaAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.actions import Action, Direction, Position
from shadow_heist.env.grid_map import GridMap, load_level
from shadow_heist.env.guard import GuardMode, GuardView
from shadow_heist.env.state_encoder import NO_GUARD, STATE_SIZE, encode, encode_exact
from shadow_heist.env.stealth_env import Observation, Outcome, StealthEnv
from shadow_heist.training.evaluator import evaluate
from shadow_heist.training.sarsa import run_sarsa_episode

CORRIDOR = "#######\n#E...T#\n#######"


def obs(row=1, col=1, has_item=False, guard=None) -> Observation:
    return Observation(thief=Position(row, col), has_item=has_item, guard=guard)


def prepared(cls):
    """Q(s, RIGHT) = 50; Q(s', RIGHT) = 100, Q(s', DOWN) = -50."""
    agent = cls(alpha=0.1, gamma=0.98, seed=0)
    agent.q_values(encode(obs(1, 1)))[Action.RIGHT] = 50.0
    next_values = agent.q_values(encode(obs(1, 2)))
    next_values[Action.RIGHT], next_values[Action.DOWN] = 100.0, -50.0
    return agent


# --------------------------------------------------------------- güncelleme
def test_sarsa_uses_the_action_actually_taken():
    """Elle hesap: hedef = -1 + 0.98 · (-50) = -50; yeni Q = 50 + 0.1 · (-100) = 40."""
    agent = prepared(SarsaAgent)
    td = agent.learn(obs(1, 1), Action.RIGHT, -1.0, obs(1, 2), False, Action.DOWN)
    assert td == pytest.approx(-100.0)
    assert agent.q_values(encode(obs(1, 1)))[Action.RIGHT] == pytest.approx(40.0)


def test_sarsa_equals_q_learning_when_the_next_action_is_greedy():
    """Sonraki eylem zaten en iyi eylemse iki algoritma aynı güncellemeyi yapar (54.7)."""
    sarsa, q_learning = prepared(SarsaAgent), prepared(QLearningAgent)
    sarsa.learn(obs(1, 1), Action.RIGHT, -1.0, obs(1, 2), False, Action.RIGHT)
    q_learning.learn(obs(1, 1), Action.RIGHT, -1.0, obs(1, 2), False)
    for agent in (sarsa, q_learning):
        assert agent.q_values(encode(obs(1, 1)))[Action.RIGHT] == pytest.approx(54.7)


def test_sarsa_terminal_target_is_the_reward_only():
    agent = prepared(SarsaAgent)
    agent.learn(obs(1, 1), Action.RIGHT, -200.0, obs(1, 2), True)
    assert agent.q_values(encode(obs(1, 1)))[Action.RIGHT] == pytest.approx(25.0)


def test_sarsa_requires_the_next_action():
    with pytest.raises(ValueError, match="next_action"):
        SarsaAgent().learn(obs(1, 1), Action.RIGHT, -1.0, obs(1, 2), False)


# ------------------------------------------------------------------- bölüm
class SpyAgent(SarsaAgent):
    """Seçilen eylemleri ve güncellemelere verilen (a, a', terminated) üçlülerini kaydeder."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.chosen, self.updates = [], []

    def act(self, observation):
        self.chosen.append(super().act(observation))
        return self.chosen[-1]

    def learn(self, observation, action, reward, next_observation, terminated, next_action=None):
        self.updates.append((action, next_action, terminated))
        return super().learn(observation, action, reward, next_observation, terminated, next_action)


def test_the_bootstrapped_action_is_the_one_executed_next():
    """Her güncellemedeki a', bir sonraki güncellemenin a'sı olmalı; eylem iki kez seçilmez."""
    env = StealthEnv(load_level("level_01"), EnvConfig(), seed=0)
    agent = SpyAgent(seed=1)
    record = run_sarsa_episode(env, agent, 0, TrainConfig(episodes=10))
    assert len(agent.updates) == record.steps
    for (_, following, _), (action, _, _) in zip(agent.updates, agent.updates[1:], strict=False):
        assert following is action
    assert agent.updates[0][0] is agent.chosen[0]


def test_timeout_still_bootstraps_with_a_next_action():
    grid = GridMap.from_string(CORRIDOR)
    env = StealthEnv(grid, EnvConfig(max_steps=3), seed=0)
    agent = SpyAgent(seed=1)
    record = run_sarsa_episode(env, agent, 0, TrainConfig(episodes=10))
    assert record.outcome is Outcome.TIMEOUT and record.steps == 3
    assert agent.updates[-1][1] is not None and agent.updates[-1][2] is False


def run_sarsa(seed, episodes=150):
    config = TrainConfig(episodes=episodes, seed=seed)
    env = StealthEnv(load_level("level_01"), EnvConfig(), seed=seed)
    agent = SarsaAgent(alpha=config.alpha, gamma=config.gamma, seed=seed + 1)
    return agent, [run_sarsa_episode(env, agent, k, config) for k in range(episodes)]


def test_same_seed_gives_the_same_sarsa_run():
    (a, history_a), (b, history_b) = run_sarsa(5), run_sarsa(5)
    assert history_a == history_b
    assert a.q_table.keys() == b.q_table.keys()
    for state, values in a.q_table.items():
        np.testing.assert_array_equal(values, b.q_table[state])


def test_sarsa_learns_the_corridor():
    grid = GridMap.from_string(CORRIDOR)
    config = TrainConfig(episodes=400, seed=0)
    env = StealthEnv(grid, EnvConfig(max_steps=60), seed=0)
    agent = SarsaAgent(seed=1)
    for episode in range(config.episodes):
        run_sarsa_episode(env, agent, episode, config)
    assert evaluate(env, agent, episodes=50).success_rate == 1.0


# ------------------------------------------------------- kovasız kodlama
def test_exact_encoding_keeps_the_guard_cell():
    guard = GuardView(Position(1, 5), Direction.WEST, GuardMode.INVESTIGATE, suspicion=1)
    key = encode_exact(obs(2, 1, True, guard))
    assert key == (2, 1, 1, 1, 5, int(Direction.WEST), 1)
    assert len(key) == STATE_SIZE
    assert encode_exact(obs(1, 3)) == (1, 3, 0, *NO_GUARD)


def test_exact_encoding_separates_what_buckets_merge():
    def guard(col):
        return GuardView(Position(1, col), Direction.WEST, GuardMode.PATROL, suspicion=0)

    one, two = obs(1, 1, guard=guard(2)), obs(1, 1, guard=guard(3))
    assert encode(one) == encode(two)
    assert encode_exact(one) != encode_exact(two)


def test_agent_uses_the_given_encoder():
    guard = GuardView(Position(1, 5), Direction.WEST, GuardMode.PATROL, suspicion=0)
    agent = QLearningAgent(epsilon=0.0, seed=0, encoder=encode_exact)
    s, s_next = obs(1, 1, guard=guard), obs(1, 2, guard=guard)
    agent.learn(s, agent.act(s), -1.0, s_next, terminated=False)
    assert set(agent.q_table) == {encode_exact(s), encode_exact(s_next)}
