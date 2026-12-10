"""Sprint 6a: haritadan bağımsız bakış, sinir ağı, DQN ajanı ve çok haritalı eğitim."""

import numpy as np
import pytest

from shadow_heist.agents.dqn_agent import DQNAgent, ReplayBuffer
from shadow_heist.agents.network import MLP, Adam
from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import DQNConfig, EnvConfig
from shadow_heist.env.actions import NUM_ACTIONS, Action, Direction, Position
from shadow_heist.env.grid_map import GridMap, load_level
from shadow_heist.env.guard import GuardMode, GuardView
from shadow_heist.env.map_knowledge import FEATURE_SIZE, PER_ACTION, MapKnowledge
from shadow_heist.env.stealth_env import Observation, StealthEnv, StepResult
from shadow_heist.experiments import generalization as experiment
from shadow_heist.experiments.summary import read_csv
from shadow_heist.training.generalization import (
    TEST_MAPS,
    TRAIN_MAPS,
    World,
    enter,
    evaluate_everywhere,
    linear_epsilon,
    mean_success,
    museum,
    shaped_reward,
    train_dqn,
    train_relative_table,
    worlds,
)
from shadow_heist.viz.plots import generalization_figure

ROOM = GridMap.from_string("#######\n#E...T#\n#.~...#\n#....G#\n#######")


def obs(row=1, col=1, has_item=False, guard=None) -> Observation:
    return Observation(thief=Position(row, col), has_item=has_item, guard=guard)


def guard_at(row, col, facing=Direction.WEST, mode=GuardMode.PATROL, suspicion=0) -> GuardView:
    return GuardView(Position(row, col), facing, mode, suspicion)


def action_features(x, action):
    return x[action * PER_ACTION : (action + 1) * PER_ACTION]


# ------------------------------------------------------------ haritadan bağımsız bakış
def test_remaining_path_goes_through_the_treasure():
    knowledge = MapKnowledge(ROOM)
    assert knowledge.remaining_path(obs(1, 1)) == 8  # hazineye 4 + geri 4
    assert knowledge.remaining_path(obs(1, 3)) == 6
    assert knowledge.remaining_path(obs(1, 5, has_item=True)) == 4
    assert knowledge.remaining_path(obs(1, 1, has_item=True)) == 0


def test_features_describe_each_move():
    x = MapKnowledge(ROOM).features(obs(1, 2, guard=guard_at(1, 4)))
    assert x.shape == (FEATURE_SIZE,)
    up, right, down = (action_features(x, a) for a in (Action.UP, Action.RIGHT, Action.DOWN))
    assert up[0] == 0  # duvar
    assert right[0] == 1 and right[1] == 1  # yürünebilir, hazineye yaklaştırır
    assert action_features(x, Action.LEFT)[1] == -1  # uzaklaştırır
    assert action_features(x, Action.WAIT)[1] == 0
    assert right[2] == 1.0  # gardiyanın bitişiği ve baktığı yön: kesin görülür
    assert down[5] == 1  # (2, 2) gölge
    assert right[4] == pytest.approx(0.5)  # gardiyana uzaklık 1
    assert right[6] == 1 and up[6] == 1  # ikisi de duyma mesafesinde (2)


def test_features_do_not_depend_on_where_the_room_is():
    """Aynı durumun ötelenmiş hali aynı sayıları vermeli; genellemenin dayanağı bu."""
    shifted = GridMap.from_string(
        "#########\n#########\n##E...T##\n##.~...##\n##....G##\n#########"
    )
    a = MapKnowledge(ROOM).features(obs(1, 2, guard=guard_at(1, 4)))
    b = MapKnowledge(shifted).features(obs(2, 3, guard=guard_at(2, 5)))
    np.testing.assert_array_equal(a, b)


def test_features_without_a_guard():
    x = MapKnowledge(ROOM).features(obs(1, 2))
    assert action_features(x, Action.RIGHT)[2] == 0
    assert action_features(x, Action.RIGHT)[4] == pytest.approx(0.01)
    assert np.isfinite(x).all()


def test_relative_key_is_the_same_in_a_shifted_room():
    shifted = GridMap.from_string(
        "#########\n#########\n##E...T##\n##.~...##\n##....G##\n#########"
    )
    a = MapKnowledge(ROOM).relative_key(obs(1, 2, guard=guard_at(1, 4)))
    b = MapKnowledge(shifted).relative_key(obs(2, 3, guard=guard_at(2, 5)))
    assert a == b
    assert a[:4] == (0, 1, 1, 2)  # UP duvar, DOWN ve LEFT uzaklaştırır, RIGHT yaklaştırır


# ------------------------------------------------------------------- sinir ağı
def test_gradients_match_numerical_derivatives():
    """Geri yayılım, her ağırlık azıcık oynatılarak ölçülen türevle aynı olmalı."""
    rng = np.random.default_rng(0)
    net = MLP((4, 6, 5, 3), rng, dtype=np.float64)
    for bias in net.parameters[1::2]:
        # Eşikler tam 0 iken bir nöron ReLU'nun kırılma noktasında (türev tanımsız) kalabilir.
        bias += rng.normal(0.0, 0.5, bias.shape)
    x, target = rng.normal(size=(7, 4)), rng.normal(size=(7, 3))

    def loss() -> float:
        return 0.5 * float(((net.predict(x) - target) ** 2).sum())

    activations = net.forward(x)
    gradients = net.gradients(activations, activations[-1] - target)
    step = 1e-6
    for parameter, gradient in zip(net.parameters, gradients, strict=True):
        for index in np.ndindex(parameter.shape):
            original = parameter[index]
            parameter[index] = original + step
            above = loss()
            parameter[index] = original - step
            below = loss()
            parameter[index] = original
            assert gradient[index] == pytest.approx((above - below) / (2 * step), abs=1e-5)


def test_network_learns_a_simple_function():
    rng = np.random.default_rng(0)
    net = MLP((2, 32, 1), rng)
    adam = Adam(net.parameters)
    x = rng.uniform(-1, 1, (256, 2)).astype(np.float32)
    y = x[:, :1] * x[:, 1:]  # doğrusal olmayan bir hedef
    for _ in range(1500):
        activations = net.forward(x)
        adam.step(net.parameters, net.gradients(activations, (activations[-1] - y) / 256), 3e-3)
    assert float(((net.predict(x) - y) ** 2).mean()) < 0.001
    assert net.parameters[0].dtype == np.float32


# ------------------------------------------------------------------- DQN
def test_replay_buffer_overwrites_the_oldest():
    buffer = ReplayBuffer(3)
    state = np.zeros(FEATURE_SIZE, dtype=np.float32)
    for reward in range(5):
        buffer.add(state, 0, float(reward), state, False)
    assert len(buffer) == 3
    assert sorted(buffer.rewards) == [2.0, 3.0, 4.0]


def test_double_dqn_target_hand_computed(monkeypatch):
    """Eylemi güncel ağ seçer, değerini hedef ağ söyler; bölüm bittiyse hedef yalnızca ödüldür."""
    agent = DQNAgent(DQNConfig(gamma=0.5, batch_size=2, warmup=2, buffer_size=2))
    buffer = ReplayBuffer(2)
    state = np.zeros(FEATURE_SIZE, dtype=np.float32)
    buffer.add(state, 1, 1.0, state, False)
    buffer.add(state, 1, 1.0, state, True)
    online = np.array([0.0, 0.0, 9.0, 0.0, 0.0])  # güncel ağ 2'yi seçer
    target = np.array([7.0, 0.0, 4.0, 0.0, 0.0])  # hedef ağ 2'ye 4 verir (en büyüğü 7 değil)

    def predict(x, parameters=None):
        return np.tile(online if parameters is None else target, (len(x), 1))

    seen = {}
    monkeypatch.setattr(agent.network, "predict", predict)
    monkeypatch.setattr(agent.network, "forward", lambda x: [x, np.zeros((len(x), NUM_ACTIONS))])
    monkeypatch.setattr(
        agent.network, "gradients", lambda a, g: seen.update(g=g) or agent.network.parameters
    )
    agent._update(buffer, Adam(agent.network.parameters), np.array([0, 1]))
    # hata = 0 − hedef; hedefler: 1 + 0.5·4 = 3 ve 1. Huber kırpması ±1, yığın boyu 2.
    np.testing.assert_allclose(seen["g"][:, 1], [-0.5, -0.5])
    assert np.count_nonzero(seen["g"]) == 2  # yalnızca yapılan eylem düzeltilir


def test_dqn_learns_which_action_pays():
    """Tek adımlık oyun: RIGHT +50, diğerleri −50. Ağ RIGHT'ı seçmeyi öğrenmeli."""
    config = DQNConfig(steps=3000, warmup=64, buffer_size=500, train_every=1, target_every=50)
    agent = DQNAgent(config)
    state = MapKnowledge(ROOM).features(obs(1, 2))
    rng = np.random.default_rng(0)
    for _ in range(config.steps):
        action = int(rng.integers(NUM_ACTIONS))
        agent.learn(state, action, 50.0 if action == Action.RIGHT else -50.0, state, True)
    values = agent.network.predict(state)
    assert values.argmax() == Action.RIGHT
    np.testing.assert_allclose(values[Action.RIGHT], 1.0, atol=0.1)  # 50 / reward_scale


def test_save_and_load_keep_the_network(tmp_path):
    agent = DQNAgent(DQNConfig(hidden=(16, 8), seed=3))
    agent.save(tmp_path / "net.npz")
    loaded = DQNAgent.load(tmp_path / "net.npz")
    for a in (agent, loaded):
        a.enter(MapKnowledge(ROOM))
    np.testing.assert_array_equal(agent.q_values(obs(1, 2)), loaded.q_values(obs(1, 2)))


def test_agent_must_enter_a_map_first():
    with pytest.raises(RuntimeError, match="enter"):
        DQNAgent().act(obs())


# ------------------------------------------------------------------- çok haritalı eğitim
def test_train_and_test_maps_never_overlap():
    assert not set(TRAIN_MAPS) & set(TEST_MAPS)
    train = {museum(12, n).tiles for n in TRAIN_MAPS}
    assert not any(museum(12, n).tiles in train for n in TEST_MAPS)


def test_shaped_reward_hand_computed():
    knowledge = MapKnowledge(ROOM)

    def result(observation, reward, terminated):
        return StepResult(observation, reward, terminated, False, {})

    # (1,1) → (1,2): kalan yol 8 → 7. F = 0.5·(−7) − (−8) = 4.5
    step = result(obs(1, 2), -1.0, False)
    assert shaped_reward(knowledge, obs(1, 1), step, 0.5) == pytest.approx(3.5)
    # Son durumda potansiyel 0: F = 0 − (−1) = 1
    end = result(obs(1, 1, True), 199.0, True)
    assert shaped_reward(knowledge, obs(1, 2, True), end, 0.5) == pytest.approx(200.0)


def test_shaping_along_a_loop_adds_up_to_zero():
    """γ = 1 iken başladığı yere dönen ajan ek ödül kazanmamalı (aksi hâlde hile yapabilirdi)."""
    knowledge = MapKnowledge(ROOM)
    path = [obs(1, 1), obs(1, 2), obs(1, 3), obs(1, 2), obs(1, 1)]
    extra = sum(
        shaped_reward(knowledge, a, StepResult(b, 0.0, False, False, {}), 1.0)
        for a, b in zip(path, path[1:], strict=False)
    )
    assert extra == 0


def test_linear_epsilon():
    config = DQNConfig(epsilon_decay_fraction=0.5)
    assert linear_epsilon(0, 100, config) == 1.0
    assert linear_epsilon(25, 100, config) == pytest.approx(0.525)
    assert linear_epsilon(50, 100, config) == pytest.approx(0.05)
    assert linear_epsilon(99, 100, config) == pytest.approx(0.05)


SMALL = DQNConfig(steps=1500, warmup=200, batch_size=32, hidden=(16,))


def test_same_seed_gives_the_same_training():
    nets = [train_dqn(SMALL, worlds(8, (1000, 1001))).network.parameters for _ in range(2)]
    for a, b in zip(*nets, strict=True):
        np.testing.assert_array_equal(a, b)
    tables = [train_relative_table(SMALL, worlds(8, (1000, 1001))).q_table for _ in range(2)]
    assert tables[0].keys() == tables[1].keys() and len(tables[0]) > 10


def test_progress_is_reported_during_training():
    steps = []
    train_dqn(SMALL, worlds(8, (1000,)), lambda agent, step: steps.append(step), 500)
    assert len(steps) == 3 and steps == sorted(steps) and steps[0] >= 500


def test_dqn_learns_an_easy_museum():
    """Gardiyansız tek oda: kısa eğitimle her zaman kaçabilmeli."""
    grid = GridMap.from_string("#####\n#E..#\n#.#.#\n#..T#\n#####")
    world = World(grid)
    world.env = StealthEnv(grid, EnvConfig(max_steps=60), seed=0)
    config = DQNConfig(steps=6000, warmup=200, train_every=2, target_every=200, hidden=(32,))
    agent = train_dqn(config, [world])
    assert mean_success(evaluate_everywhere(agent, [world], 50)) > 0.95


def test_enter_switches_the_map():
    a, b = World(museum(8, 0)), World(museum(8, 1))
    dqn, table = DQNAgent(), QLearningAgent()
    for world in (a, b):
        enter(dqn, world.knowledge)
        enter(table, world.knowledge)
        assert dqn.knowledge is world.knowledge
        assert table.encoder == world.knowledge.relative_key


# ------------------------------------------------------------------- deney (kısa, uçtan uca)
def test_generalization_experiment_end_to_end(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "out"
    assert experiment.run(raw, out, experiment.QUICK, seeds=(0,), workers=1) == 3
    assert experiment.run(raw, out, experiment.QUICK, seeds=(0,), workers=1) == 0  # önbellek
    methods = [r["method"] for r in read_csv(out / "summary.csv")]
    assert methods == [*experiment.LEARNERS, *experiment.BASELINES]
    assert len(read_csv(out / "maps.csv")) == 3 * experiment.QUICK.test_maps
    assert generalization_figure(out).stat().st_size > 10_000
    agent = DQNAgent.load(experiment.weights_path(raw, 0, experiment.QUICK))
    agent.enter(MapKnowledge(load_level("level_01")))
    assert agent.act(obs(1, 1)) in Action
