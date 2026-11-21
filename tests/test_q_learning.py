"""Durum kodlaması, Q-Learning güncellemesi, ε azalması ve eğitim testleri."""

import numpy as np
import pytest

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.agents.shortest_path_agent import ShortestPathAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.actions import Action, Direction, Position
from shadow_heist.env.grid_map import GridMap, load_level
from shadow_heist.env.guard import GuardMode, GuardView
from shadow_heist.env.state_encoder import NO_GUARD, bucket, encode
from shadow_heist.env.stealth_env import Observation, StealthEnv
from shadow_heist.training.evaluator import evaluate
from shadow_heist.training.trainer import epsilon_at, train

CORRIDOR = "#######\n#E...T#\n#######"
NO_SLIP = EnvConfig(slip_prob=0.0)


def obs(row=1, col=1, has_item=False, guard=None) -> Observation:
    return Observation(thief=Position(row, col), has_item=has_item, guard=guard)


# ------------------------------------------------------------ durum kodlaması
@pytest.mark.parametrize(
    ("delta", "expected"),
    [(-5, -2), (-3, -2), (-2, -1), (-1, -1), (0, 0), (1, 1), (2, 1), (3, 2), (7, 2)],
)
def test_bucket(delta, expected):
    assert bucket(delta) == expected


def test_encode_with_guard():
    guard = GuardView(Position(1, 5), Direction.WEST, GuardMode.INVESTIGATE, suspicion=1)
    assert encode(obs(2, 1, True, guard)) == (2, 1, 1, -1, 2, int(Direction.WEST), 1)


def test_encode_without_guard():
    assert encode(obs(1, 3)) == (1, 3, 0, *NO_GUARD)


def test_suspicion_is_not_part_of_state():
    a = GuardView(Position(1, 5), Direction.WEST, GuardMode.PATROL, suspicion=0)
    b = GuardView(Position(1, 5), Direction.WEST, GuardMode.PATROL, suspicion=1)
    assert encode(obs(guard=a)) == encode(obs(guard=b))


# --------------------------------------------------------------- güncelleme
def test_td_update_matches_hand_computation():
    """Elle hesaplanmış örnek: Q(s,RIGHT)=2, max Q(s')=10, r=-1, α=0.5, γ=0.9.

    hedef = -1 + 0.9 · 10 = 8; TD hatası = 8 - 2 = 6; yeni Q = 2 + 0.5 · 6 = 5.
    """
    agent = QLearningAgent(alpha=0.5, gamma=0.9, seed=0)
    s, s_next = obs(1, 1), obs(1, 2)
    agent.q_values(encode(s))[Action.RIGHT] = 2.0
    agent.q_values(encode(s_next))[:] = [10.0, 3.0, 0.0, -4.0, 1.0]
    td = agent.learn(s, Action.RIGHT, -1.0, s_next, terminated=False)
    assert td == pytest.approx(6.0)
    assert agent.q_values(encode(s))[Action.RIGHT] == pytest.approx(5.0)


def test_terminal_update_ignores_next_state():
    agent = QLearningAgent(alpha=0.5, gamma=0.9, seed=0)
    s, s_next = obs(1, 1), obs(1, 2)
    agent.q_values(encode(s_next))[:] = 100.0
    agent.learn(s, Action.RIGHT, 200.0, s_next, terminated=True)
    assert agent.q_values(encode(s))[Action.RIGHT] == pytest.approx(100.0)  # 0 + 0.5 · 200


def test_truncated_update_still_bootstraps():
    """Zaman aşımı terminated=False ile gelir; gelecek değer kullanılmaya devam eder."""
    agent = QLearningAgent(alpha=1.0, gamma=0.5, seed=0)
    s, s_next = obs(1, 1), obs(1, 2)
    agent.q_values(encode(s_next))[:] = 10.0
    agent.learn(s, Action.RIGHT, -1.0, s_next, terminated=False)
    assert agent.q_values(encode(s))[Action.RIGHT] == pytest.approx(4.0)  # -1 + 0.5 · 10


# ------------------------------------------------------------- eylem seçimi
def test_greedy_picks_best_action():
    agent = QLearningAgent(epsilon=0.0, seed=0)
    agent.q_values(encode(obs()))[:] = [0.0, 0.0, 0.0, 5.0, 0.0]
    assert all(agent.act(obs()) is Action.RIGHT for _ in range(20))
    assert agent.last_action_explored is False


def test_ties_are_broken_randomly():
    agent = QLearningAgent(epsilon=0.0, seed=0)
    assert {agent.act(obs()) for _ in range(200)} == set(Action)


def test_full_epsilon_explores():
    agent = QLearningAgent(epsilon=1.0, seed=0)
    agent.act(obs())
    assert agent.last_action_explored is True


def test_evaluation_mode_turns_off_exploration_temporarily():
    agent = QLearningAgent(epsilon=0.7, seed=0)
    with agent.evaluation():
        assert agent.epsilon == 0.0
    assert agent.epsilon == 0.7


def test_epsilon_decays_exponentially_then_stays():
    config = TrainConfig(
        episodes=1000, epsilon_start=1.0, epsilon_end=0.01, epsilon_decay_fraction=0.5
    )
    assert epsilon_at(0, config) == pytest.approx(1.0)
    assert epsilon_at(250, config) == pytest.approx(0.1)  # yarı yolda: √(1 · 0.01)
    assert epsilon_at(500, config) == pytest.approx(0.01)
    assert epsilon_at(999, config) == pytest.approx(0.01)


# ------------------------------------------------------------ kaydet / yükle
def test_save_and_load_roundtrip(tmp_path):
    agent = QLearningAgent(alpha=0.2, gamma=0.9, seed=0)
    agent.q_values((1, 2, 0, 0, 0, -1, 0))[:] = [1, 2, 3, 4, 5]
    agent.q_values((3, 4, 1, -2, 1, 2, 1))[:] = [-1.5, 0, 0, 0, 9]
    path = tmp_path / "q.npz"
    agent.save(path)
    loaded = QLearningAgent.load(path)
    assert loaded.alpha == 0.2 and loaded.gamma == 0.9 and loaded.epsilon == 0.0
    assert loaded.q_table.keys() == agent.q_table.keys()
    for key, values in agent.q_table.items():
        np.testing.assert_allclose(loaded.q_table[key], values)


# ------------------------------------------------------------------- eğitim
def test_agent_learns_corridor_heist():
    env = StealthEnv(GridMap.from_string(CORRIDOR), NO_SLIP, seed=0)
    agent = QLearningAgent(seed=1)
    history = train(env, agent, TrainConfig(episodes=300, seed=0))
    assert len(history) == 300
    report = evaluate(env, agent, episodes=20)
    assert report.success_rate == 1.0
    assert report.mean_steps == 8  # 4 adım git, 4 adım dön: en kısa yol


def test_training_is_reproducible():
    def run(seed):
        env = StealthEnv(load_level("level_01"), seed=seed)
        agent = QLearningAgent(seed=seed + 1)
        history = train(env, agent, TrainConfig(episodes=30, seed=seed))
        return [(r.total_reward, r.steps, r.outcome) for r in history]

    assert run(3) == run(3)
    assert run(3) != run(4)


# ------------------------------------------------- karşılaştırma ajanı
def test_shortest_path_agent_escapes_without_guard():
    grid = load_level("level_02")
    env = StealthEnv(grid, EnvConfig(guard_enabled=False), seed=0)
    report = evaluate(env, ShortestPathAgent(grid), episodes=30)
    assert report.success_rate == 1.0


def test_evaluation_report_rates_add_up():
    env = StealthEnv(load_level("level_01"), seed=0)
    report = evaluate(env, ShortestPathAgent(load_level("level_01")), episodes=50)
    assert report.success_rate + report.detection_rate + report.timeout_rate == pytest.approx(1.0)
    assert report.episodes == 50
