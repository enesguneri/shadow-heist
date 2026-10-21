"""Rastgele ajan ve bölüm oynatma testleri."""

from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.config import EnvConfig
from shadow_heist.env.actions import Action
from shadow_heist.env.grid_map import load_level
from shadow_heist.env.stealth_env import Outcome, StealthEnv
from shadow_heist.training.rollout import run_episode


def test_random_agent_returns_valid_actions():
    agent = RandomAgent(seed=0)
    actions = {agent.act(None) for _ in range(200)}
    assert actions == set(Action)


def test_random_agent_is_reproducible():
    a, b = RandomAgent(seed=5), RandomAgent(seed=5)
    assert [a.act(None) for _ in range(50)] == [b.act(None) for _ in range(50)]


def test_random_episodes_finish_on_real_levels():
    seen_outcomes = set()
    for level in ("level_01", "level_02"):
        env = StealthEnv(load_level(level), EnvConfig(max_steps=200), seed=0)
        agent = RandomAgent(seed=0)
        for _ in range(50):
            result = run_episode(env, agent)
            assert 1 <= result.steps <= 200
            seen_outcomes.add(result.outcome)
    # Gardiyanlı haritalarda rastgele ajan er ya da geç görülür veya yakalanır.
    assert seen_outcomes & {Outcome.DETECTED, Outcome.CAUGHT}


def test_episode_result_matches_scripted_escape():
    config = EnvConfig(slip_prob=0.0, guard_enabled=False)
    env = StealthEnv(load_level("level_01"), config, seed=0)

    class ScriptedAgent(RandomAgent):
        """level_01'de girişten hazineye ve geri dönen sabit rota."""

        route = [Action.RIGHT, Action.RIGHT, Action.DOWN, Action.DOWN, Action.RIGHT,
                 Action.RIGHT, Action.UP, Action.RIGHT]  # fmt: skip

        def __init__(self):
            super().__init__(seed=0)
            back = {Action.RIGHT: Action.LEFT, Action.LEFT: Action.RIGHT,
                    Action.UP: Action.DOWN, Action.DOWN: Action.UP}  # fmt: skip
            self.plan = iter(self.route + [back[a] for a in reversed(self.route)])

        def act(self, observation):
            return next(self.plan)

    result = run_episode(env, ScriptedAgent())
    assert result.outcome is Outcome.ESCAPED
    assert result.picked_item is True
    assert result.steps == 16
    assert result.total_reward == 16 * -1.0 + 50.0 + 200.0
