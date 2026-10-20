"""Ortam (StealthEnv) testleri."""

import pytest

from shadow_heist.config import EnvConfig, RewardConfig
from shadow_heist.env.actions import Action, Position
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.rewards import StepEvents, compute_reward
from shadow_heist.env.stealth_env import Outcome, StealthEnv

# Koridor: E ile T arasında 3 adım. Kayma kapalıyken tamamen öngörülebilir.
CORRIDOR = """
#######
#E...T#
#######
"""
NO_SLIP = EnvConfig(slip_prob=0.0)
REWARDS = RewardConfig()


def make_env(config: EnvConfig = NO_SLIP, seed: int | None = 0) -> StealthEnv:
    env = StealthEnv(GridMap.from_string(CORRIDOR), config=config, seed=seed)
    env.reset()
    return env


def walk(env: StealthEnv, actions):
    return [env.step(a) for a in actions]


def test_reset_places_thief_at_entrance_without_item():
    env = StealthEnv(GridMap.from_string(CORRIDOR))
    observation, info = env.reset(seed=1)
    assert observation.thief == Position(1, 1)
    assert observation.has_item is False
    assert info["step"] == 0


def test_step_before_reset_raises():
    env = StealthEnv(GridMap.from_string(CORRIDOR))
    with pytest.raises(RuntimeError):
        env.step(Action.RIGHT)


def test_invalid_action_raises():
    env = make_env()
    with pytest.raises(ValueError):
        env.step(7)


def test_move_costs_one_step_reward():
    env = make_env()
    result = env.step(Action.RIGHT)
    assert result.observation.thief == Position(1, 2)
    assert result.reward == REWARDS.step
    assert not result.terminated and not result.truncated


def test_wall_bump_keeps_position_and_adds_penalty():
    env = make_env()
    result = env.step(Action.UP)
    assert result.observation.thief == Position(1, 1)
    assert result.info["bumped_wall"] is True
    assert result.reward == REWARDS.step + REWARDS.wall_bump


def test_wait_stays_in_place():
    env = make_env()
    result = env.step(Action.WAIT)
    assert result.observation.thief == Position(1, 1)
    assert result.reward == REWARDS.step


def test_picking_up_treasure_rewards_once():
    env = make_env()
    *_, pickup = walk(env, [Action.RIGHT] * 4)
    assert pickup.observation.has_item is True
    assert pickup.info["picked_item"] is True
    assert pickup.reward == REWARDS.step + REWARDS.item_pickup
    # Hazinenin üzerinde beklemek ödülü tekrar vermez.
    again = env.step(Action.WAIT)
    assert again.info["picked_item"] is False
    assert again.reward == REWARDS.step


def test_reaching_exit_without_item_does_not_end_episode():
    env = make_env()
    walk(env, [Action.RIGHT])
    result = env.step(Action.LEFT)
    assert result.observation.thief == Position(1, 1)
    assert not result.terminated


def test_escape_with_item_terminates():
    env = make_env()
    *_, escape = walk(env, [Action.RIGHT] * 4 + [Action.LEFT] * 4)
    assert escape.terminated is True
    assert escape.truncated is False
    assert escape.info["outcome"] is Outcome.ESCAPED
    assert escape.reward == REWARDS.step + REWARDS.escape


def test_timeout_is_truncation_not_termination():
    env = make_env(config=EnvConfig(max_steps=3, slip_prob=0.0))
    results = walk(env, [Action.WAIT] * 3)
    assert not results[1].truncated
    assert results[-1].truncated is True
    assert results[-1].terminated is False
    assert results[-1].info["outcome"] is Outcome.TIMEOUT


def test_step_after_episode_end_raises():
    env = make_env(config=EnvConfig(max_steps=1, slip_prob=0.0))
    env.step(Action.WAIT)
    with pytest.raises(RuntimeError):
        env.step(Action.WAIT)


def test_full_slip_always_moves_perpendicular():
    open_room = "#####\n#...#\n#.E.#\n#..T#\n#####"
    env = StealthEnv(GridMap.from_string(open_room), EnvConfig(slip_prob=1.0), seed=3)
    for _ in range(20):
        env.reset()
        result = env.step(Action.UP)
        assert result.info["slipped"] is True
        assert result.info["executed_action"] in (Action.LEFT, Action.RIGHT)


def test_wait_never_slips():
    env = make_env(config=EnvConfig(slip_prob=1.0))
    result = env.step(Action.WAIT)
    assert result.info["slipped"] is False


def test_slip_rate_matches_probability():
    # Dikey koridor: yalnızca UP denendiği için hırsız asla çıkışa geri dönemez,
    # bölüm 5000 adım boyunca sürer. Yan kaymalar duvara çarpar.
    vertical = "###\n#T#\n#.#\n#E#\n###"
    env = StealthEnv(GridMap.from_string(vertical), EnvConfig(slip_prob=0.2, max_steps=10_000))
    env.reset(seed=123)
    slips = sum(env.step(Action.UP).info["slipped"] for _ in range(5000))
    assert 0.17 < slips / 5000 < 0.23


def test_same_seed_reproduces_trajectory():
    config = EnvConfig(slip_prob=0.5)
    actions = [Action.RIGHT, Action.RIGHT, Action.LEFT, Action.RIGHT] * 5

    def trajectory(seed):
        env = StealthEnv(GridMap.from_string(CORRIDOR), config)
        env.reset(seed=seed)
        return [(r.observation, r.info["slipped"]) for r in walk(env, actions)]

    assert trajectory(7) == trajectory(7)
    assert trajectory(7) != trajectory(8)


def test_render_ascii_shows_thief_and_hides_taken_treasure():
    env = make_env()
    assert env.render_ascii().splitlines()[1] == "#@...T#"
    walk(env, [Action.RIGHT] * 4)
    assert env.render_ascii().splitlines()[1] == "#E...@#"
    env.step(Action.LEFT)
    assert env.render_ascii().splitlines()[1] == "#E..@.#"


def test_compute_reward_sums_events():
    events = StepEvents(bumped_wall=True, picked_item=True, escaped=True)
    expected = REWARDS.step + REWARDS.wall_bump + REWARDS.item_pickup + REWARDS.escape
    assert compute_reward(events, REWARDS) == expected


@pytest.mark.parametrize("kwargs", [{"max_steps": 0}, {"slip_prob": -0.1}, {"slip_prob": 1.5}])
def test_invalid_config_is_rejected(kwargs):
    with pytest.raises(ValueError):
        EnvConfig(**kwargs)
