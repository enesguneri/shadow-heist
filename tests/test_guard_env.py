"""Gardiyanın ortamla bütünleşmesi: yakalanma, alarm, ödüller ve tekrarlanabilirlik."""

from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.config import EnvConfig, GuardConfig, RewardConfig
from shadow_heist.env.actions import Action, Direction, Position
from shadow_heist.env.grid_map import GridMap, load_level
from shadow_heist.env.guard import GuardMode
from shadow_heist.env.stealth_env import Outcome, StealthEnv

REWARDS = RewardConfig()
# Kör ve sağır gardiyan: yalnızca devriye gezer. Yakalanma senaryolarını izole eder.
BLIND = GuardConfig(
    pause_prob=0.0,
    wander_prob=0.0,
    detect_prob_near=0.0,
    detect_prob_far=0.0,
    hearing_prob=0.0,
)
# Keskin gözlü gardiyan: menzildeki her şeyi kesin görür.
SHARP = GuardConfig(
    pause_prob=0.0,
    wander_prob=0.0,
    detect_prob_near=1.0,
    detect_prob_far=1.0,
    hearing_prob=0.0,
    alarm_threshold=2,
)


def make_env(text: str, guard: GuardConfig, facing: Direction | None = None) -> StealthEnv:
    env = StealthEnv(GridMap.from_string(text), EnvConfig(slip_prob=0.0, guard=guard), seed=0)
    env.reset()
    env.guard.waypoint_index = 0
    if facing is not None:
        env.guard.facing = facing
    return env


def test_observation_contains_guard_view():
    env = StealthEnv(load_level("level_01"), seed=0)
    observation, _ = env.reset()
    assert observation.guard is not None
    assert observation.guard.position == env.grid_map.guard_start
    assert observation.guard.mode is GuardMode.PATROL
    assert observation.guard.suspicion == 0


def test_guard_can_be_disabled():
    env = StealthEnv(load_level("level_01"), EnvConfig(guard_enabled=False), seed=0)
    observation, _ = env.reset()
    assert env.guard is None and observation.guard is None


def test_thief_walking_into_guard_is_caught():
    # Gardiyan (1,3)'ten devriye noktası (1,4)'e gider ve orada kalır.
    env = make_env("#######\n#E.G1T#\n#######", BLIND)
    env.step(Action.RIGHT)  # Hırsız (1,2); gardiyan (1,4).
    env.step(Action.RIGHT)  # Hırsız (1,3).
    result = env.step(Action.RIGHT)  # Hırsız gardiyanın hücresine girer.
    assert result.terminated
    assert result.info["outcome"] is Outcome.CAUGHT
    assert result.reward == REWARDS.step + REWARDS.caught


def test_guard_walking_into_thief_catches():
    # Gardiyan (1,5)'ten devriye noktası (1,2)'ye yürür; hırsız (1,2)'de bekler.
    env = make_env("#########\n#E1..G.T#\n#########", BLIND)
    env.step(Action.RIGHT)  # Hırsız (1,2); gardiyan (1,4).
    assert not env.step(Action.WAIT).terminated  # Gardiyan (1,3).
    result = env.step(Action.WAIT)  # Gardiyan (1,2) = hırsız.
    assert result.info["outcome"] is Outcome.CAUGHT
    assert result.observation.guard.position == result.observation.thief


def test_being_spotted_is_penalized_then_alarm_ends_episode():
    # Gardiyan (1,6)'da batıya bakıyor; koridorun tamamı görüş alanında.
    env = make_env("#########\n#E...1GT#\n#########", SHARP, facing=Direction.WEST)
    first = env.step(Action.RIGHT)
    assert first.info["spotted"] and not first.terminated
    assert first.reward == REWARDS.step + REWARDS.spotted
    assert first.observation.guard.mode is GuardMode.INVESTIGATE
    assert first.observation.guard.suspicion == 1

    second = env.step(Action.WAIT)
    assert second.terminated
    assert second.info["outcome"] is Outcome.DETECTED
    assert second.reward == REWARDS.step + REWARDS.spotted + REWARDS.caught


def test_same_seed_reproduces_episode_with_guard():
    def trajectory(seed: int):
        env = StealthEnv(load_level("level_02"), seed=seed)
        agent = RandomAgent(seed=seed)
        observation, _ = env.reset()
        states = [observation]
        done = False
        while not done:
            observation, _, terminated, truncated, _ = env.step(agent.act(observation))
            states.append(observation)
            done = terminated or truncated
        return states

    assert trajectory(11) == trajectory(11)
    assert trajectory(11) != trajectory(12)


def test_render_shows_guard_arrow_and_vision_cone():
    env = make_env("#########\n#E...1GT#\n#########", SHARP, facing=Direction.WEST)
    row = env.render_ascii().splitlines()[1]
    assert row[6] == "<"
    assert row[2:6] == "::::"  # Gardiyanın batısındaki 4 hücre görüş alanında.
    assert row[1] == "@"


def test_guard_vision_cells_empty_without_guard():
    env = StealthEnv(load_level("level_01"), EnvConfig(guard_enabled=False), seed=0)
    env.reset()
    assert env.guard_visible_cells() == set()
    assert Position(1, 1) == env.grid_map.start
