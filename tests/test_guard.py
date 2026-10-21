"""Yol bulma ve reaktif gardiyan (FSM) testleri.

Gardiyanın davranışı olasılıksaldır. Testlerde olasılıklar 0 veya 1 yapılarak her kural
tek başına ve öngörülebilir biçimde sınanır.
"""

import numpy as np
import pytest

from shadow_heist.config import GuardConfig
from shadow_heist.env.actions import Direction, Position
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.guard import Guard, GuardMode
from shadow_heist.env.pathfinding import Pathfinder

# Devriye koridoru: gardiyan (1,4), devriye noktaları (1,2) ve (1,6).
CORRIDOR = """
#########
#E1.G.2T#
#########
"""
# Açık oda: gardiyan ortada (3,3), devriye noktası köşede.
ROOM = """
#######
#E...1#
#.....#
#..G..#
#.....#
#....T#
#######
"""
# Deterministik gardiyan: hiç durmaz, sapmaz; her şeyi kesin görür ve duyar.
STRICT = GuardConfig(
    pause_prob=0.0,
    wander_prob=0.0,
    detect_prob_near=1.0,
    detect_prob_far=1.0,
    hearing_prob=1.0,
    alarm_threshold=2,
    investigate_linger=2,
    suspicion_decay_steps=3,
)


def make_guard(text: str, config: GuardConfig = STRICT, facing=Direction.EAST) -> Guard:
    grid = GridMap.from_string(text)
    guard = Guard(grid, config, Pathfinder(grid))
    guard.reset(np.random.default_rng(0))
    guard.facing = facing
    guard.waypoint_index = 0
    return guard


# ---------------------------------------------------------------- yol bulma
def test_pathfinder_next_step_and_distances():
    grid = GridMap.from_string(CORRIDOR)
    finder = Pathfinder(grid)
    assert finder.distances_to(Position(1, 2))[Position(1, 6)] == 4
    assert finder.next_step(Position(1, 4), Position(1, 2)) == Position(1, 3)
    assert finder.next_step(Position(1, 2), Position(1, 2)) == Position(1, 2)


def test_pathfinder_goes_around_walls():
    grid = GridMap.from_string("#####\n#E.T#\n#.#.#\n#...#\n#####")
    finder = Pathfinder(grid)
    assert finder.distances_to(Position(3, 3))[Position(1, 1)] == 4
    assert finder.next_step(Position(1, 2), Position(3, 2)) in (Position(1, 1), Position(1, 3))


# ------------------------------------------------------------------ devriye
def test_patrol_cycles_through_waypoints_facing_movement():
    guard = make_guard(CORRIDOR)
    positions, facings = [], []
    for _ in range(12):
        guard.act(np.random.default_rng(0))
        positions.append(guard.position.col)
        facings.append(guard.facing)
    # 4 → 2'ye gider, 6'ya döner, tekrar 2'ye...
    assert positions[:2] == [3, 2]
    assert 6 in positions and positions.count(2) >= 2
    assert facings[0] is Direction.WEST
    assert Direction.EAST in facings


def test_pausing_guard_only_turns():
    guard = make_guard(CORRIDOR, GuardConfig(pause_prob=1.0, wander_prob=0.0))
    rng = np.random.default_rng(1)
    facings = set()
    for _ in range(40):
        guard.act(rng)
        assert guard.position == Position(1, 4)
        facings.add(guard.facing)
    assert facings == set(Direction)


def test_random_start_conditions_vary_with_seed():
    grid = GridMap.from_string(CORRIDOR)
    guard = Guard(grid, GuardConfig(), Pathfinder(grid))
    starts = set()
    for seed in range(30):
        guard.reset(np.random.default_rng(seed))
        starts.add((guard.facing, guard.waypoint_index))
        assert guard.position == grid.guard_start
        assert guard.mode is GuardMode.PATROL and guard.suspicion == 0
    assert len(starts) > 4


# ---------------------------------------------------------------------- algı
def test_spotting_raises_suspicion_and_starts_investigation():
    guard = make_guard(ROOM, facing=Direction.EAST)
    perception = guard.perceive(
        Position(3, 5), thief_made_noise=False, rng=np.random.default_rng(0)
    )
    assert perception.visible and perception.spotted
    assert not perception.alarm
    assert guard.suspicion == 1
    assert guard.mode is GuardMode.INVESTIGATE
    assert guard.target == Position(3, 5)


def test_second_spotting_triggers_alarm():
    guard = make_guard(ROOM, facing=Direction.EAST)
    rng = np.random.default_rng(0)
    guard.perceive(Position(3, 5), False, rng)
    assert guard.perceive(Position(3, 5), False, rng).alarm


def test_thief_behind_guard_is_not_seen():
    guard = make_guard(ROOM, facing=Direction.EAST)
    perception = guard.perceive(Position(3, 1), False, np.random.default_rng(0))
    assert not perception.visible and not perception.spotted
    assert guard.mode is GuardMode.PATROL


def test_visible_but_unlucky_roll_is_not_spotted():
    config = GuardConfig(detect_prob_near=0.0, detect_prob_far=0.0)
    guard = make_guard(ROOM, config, facing=Direction.EAST)
    perception = guard.perceive(Position(3, 5), False, np.random.default_rng(0))
    assert perception.visible and not perception.spotted
    assert guard.suspicion == 0


def test_noise_nearby_makes_guard_turn_and_investigate():
    guard = make_guard(ROOM, facing=Direction.EAST)
    perception = guard.perceive(Position(1, 3), thief_made_noise=True, rng=np.random.default_rng(0))
    assert perception.heard and not perception.spotted
    assert guard.mode is GuardMode.INVESTIGATE
    assert guard.facing is Direction.NORTH
    assert guard.suspicion == 0  # Duymak şüpheyi artırmaz, sadece araştırma başlatır.


def test_silence_or_distance_is_not_heard():
    guard = make_guard(ROOM, facing=Direction.EAST)
    rng = np.random.default_rng(0)
    assert not guard.perceive(Position(1, 3), thief_made_noise=False, rng=rng).heard
    assert not guard.perceive(Position(1, 1), thief_made_noise=True, rng=rng).heard  # Mesafe 4.


def test_suspicion_decays_after_calm_steps():
    guard = make_guard(ROOM, facing=Direction.EAST)
    rng = np.random.default_rng(0)
    guard.perceive(Position(3, 5), False, rng)
    for _ in range(STRICT.suspicion_decay_steps):
        guard.perceive(Position(3, 1), False, rng)  # Arkasında: görmez, duymaz.
    assert guard.suspicion == 0


# ------------------------------------------------------------------- araştırma
def test_investigation_walks_lingers_then_returns_to_patrol():
    guard = make_guard(ROOM, facing=Direction.EAST)
    rng = np.random.default_rng(0)
    guard.perceive(Position(3, 5), False, rng)

    guard.act(rng)
    guard.act(rng)
    assert guard.position == Position(3, 5)  # 2 adımda hedefe ulaştı.
    for _ in range(STRICT.investigate_linger):
        guard.act(rng)
        assert guard.position == Position(3, 5)  # Etrafa bakarak bekler.
        assert guard.mode is GuardMode.INVESTIGATE
    guard.act(rng)
    assert guard.mode is GuardMode.PATROL
    assert guard.target is None


def test_guard_requires_guard_on_map():
    grid = GridMap.from_string("#####\n#E.T#\n#####")
    with pytest.raises(ValueError):
        Guard(grid, GuardConfig(), Pathfinder(grid))


def test_direction_toward():
    origin = Position(3, 3)
    assert Direction.toward(origin, Position(1, 3)) is Direction.NORTH
    assert Direction.toward(origin, Position(3, 6)) is Direction.EAST
    assert Direction.toward(origin, Position(5, 4)) is Direction.SOUTH
    assert Direction.toward(origin, Position(4, 0)) is Direction.WEST
    assert Direction.toward(origin, origin) is None
