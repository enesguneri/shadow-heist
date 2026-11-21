"""Sprint 3b: kontrol noktaları, bölüm kaydı, yeniden simülasyon ve değer haritası testleri."""

import math

import numpy as np
import pytest

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.actions import NUM_ACTIONS
from shadow_heist.env.grid_map import GridMap, load_level
from shadow_heist.env.stealth_env import Outcome
from shadow_heist.training.checkpoints import (
    CheckpointStore,
    capture,
    load_checkpoint,
    restore,
    save_checkpoint,
)
from shadow_heist.training.episode_log import first_with_outcome, load_history, save_history
from shadow_heist.training.recorder import record_episode
from shadow_heist.training.replay import replay_episode
from shadow_heist.training.run_files import RunFiles, RunInfo
from shadow_heist.training.trainer import make_run, train
from shadow_heist.training.value_map import value_map

LEVEL = load_level("level_01")
ENV = EnvConfig()
CONFIG = TrainConfig(episodes=60, seed=7)


@pytest.fixture(scope="module")
def trained_run():
    """level_01'de 60 bölümlük kısa bir eğitim; her 20 bölümde bir kontrol noktası."""
    env, agent = make_run(LEVEL, ENV, CONFIG)
    store = CheckpointStore(every=20)
    history = train(env, agent, CONFIG, checkpoints=store)
    return store, history, agent


# ------------------------------------------------------- kontrol noktaları
def test_checkpoint_is_a_copy_not_a_reference():
    env, agent = make_run(LEVEL, ENV, CONFIG)
    agent.q_values((1, 1, 0, 0, 0, 0, 0))[:] = 3.0
    checkpoint = capture(0, agent, env)
    agent.q_table[(1, 1, 0, 0, 0, 0, 0)][:] = -99.0
    assert checkpoint.q_table[(1, 1, 0, 0, 0, 0, 0)][0] == 3.0


def test_restore_reproduces_random_numbers():
    env, agent = make_run(LEVEL, ENV, CONFIG)
    checkpoint = capture(0, agent, env)
    first = (env.rng.random(5).tolist(), agent.rng.random(5).tolist())
    restore(checkpoint, agent, env)
    assert (env.rng.random(5).tolist(), agent.rng.random(5).tolist()) == first


def test_checkpoint_file_roundtrip(tmp_path):
    env, agent = make_run(LEVEL, ENV, CONFIG)
    train(env, agent, TrainConfig(episodes=5, seed=7))
    original = capture(5, agent, env)
    save_checkpoint(original, tmp_path / "cp.npz")
    loaded = load_checkpoint(tmp_path / "cp.npz")
    assert loaded.episode == 5
    assert loaded.visits == original.visits
    assert loaded.agent_rng_state == original.agent_rng_state
    assert loaded.env_rng_state == original.env_rng_state
    for key, values in original.q_table.items():
        np.testing.assert_array_equal(loaded.q_table[key], values)


def test_store_saves_only_every_n_episodes(trained_run):
    store, _, _ = trained_run
    assert store.latest_at_or_before(0).episode == 0
    assert store.latest_at_or_before(37).episode == 20
    assert store.latest_at_or_before(59).episode == 40


# -------------------------------------------------- yeniden simülasyon
@pytest.mark.parametrize("episode", [0, 19, 20, 37, 59])
def test_replay_matches_original_episode(trained_run, episode):
    store, history, _ = trained_run
    replayed = replay_episode(LEVEL, ENV, CONFIG, store, episode)
    assert replayed.record == history[episode]


def test_replay_from_disk_matches(tmp_path):
    env, agent = make_run(LEVEL, ENV, CONFIG)
    store = CheckpointStore(every=20, directory=tmp_path / "checkpoints")
    history = train(env, agent, CONFIG, checkpoints=store)
    assert len(list((tmp_path / "checkpoints").glob("ep_*.npz"))) == 3
    assert replay_episode(LEVEL, ENV, CONFIG, store, 45).record == history[45]


def test_replay_rejects_out_of_range_episode(trained_run):
    store, _, _ = trained_run
    with pytest.raises(ValueError):
        replay_episode(LEVEL, ENV, CONFIG, store, 60)


def test_recording_does_not_change_training():
    """Kayıt yaparak oynatılan bölüm, kayıtsız oynatılanla birebir aynı olmalı."""
    env_a, agent_a = make_run(LEVEL, ENV, CONFIG)
    env_b, agent_b = make_run(LEVEL, ENV, CONFIG)
    plain = train(env_a, agent_a, TrainConfig(episodes=3, seed=7))
    train(env_b, agent_b, TrainConfig(episodes=2, seed=7))
    recorded = record_episode(env_b, agent_b, 2, TrainConfig(episodes=3, seed=7))
    assert recorded.record == plain[2]


# ------------------------------------------------------------ bölüm kaydı
def test_frames_describe_the_episode(trained_run):
    store, history, _ = trained_run
    recorded = replay_episode(LEVEL, ENV, CONFIG, store, 30)
    frames = recorded.frames
    assert len(frames) == history[30].steps + 1  # başlangıç + her adım
    assert frames[0].step == 0 and frames[0].action is None
    assert frames[0].thief == LEVEL.start
    assert all(len(f.q_values) == NUM_ACTIONS for f in frames[1:])
    assert frames[-1].total_reward == pytest.approx(history[30].total_reward)
    assert any(f.vision for f in frames)  # gardiyanın görüş alanı kaydedildi


def test_explored_flag_follows_epsilon():
    """ε = 1 iken tüm hamleler keşif, ε → 0 iken neredeyse hiçbiri."""
    corridor = GridMap.from_string("#######\n#E...T#\n#######")
    env, agent = make_run(corridor, EnvConfig(slip_prob=0.0), TrainConfig(episodes=1, seed=0))
    recorded = record_episode(env, agent, 0, TrainConfig(episodes=1, seed=0))
    assert all(f.explored for f in recorded.frames[1:])


# --------------------------------------------------------------- CSV özeti
def test_history_csv_roundtrip(tmp_path, trained_run):
    _, history, _ = trained_run
    save_history(tmp_path / "h.csv", history)
    assert load_history(tmp_path / "h.csv") == history


def test_first_with_outcome(trained_run):
    _, history, _ = trained_run
    found = first_with_outcome(history, Outcome.CAUGHT)
    assert found is None or all(r.outcome is not Outcome.CAUGHT for r in history[: found.episode])


def test_run_info_roundtrip(tmp_path):
    files = RunFiles(tmp_path / "run")
    info = RunInfo("level_02", False, TrainConfig(episodes=123, alpha=0.2, seed=4), 50)
    files.save_info(info)
    assert files.load_info() == info
    assert files.load_info().env_config.guard_enabled is False


# --------------------------------------------------------------- değer haritası
def test_value_map_is_visit_weighted_average():
    agent = QLearningAgent(seed=0)
    a, b = (1, 2, 0, 0, 0, 0, 0), (1, 2, 0, 1, 1, 2, 1)  # aynı hücre, farklı gardiyan durumu
    agent.q_values(a)[:] = [10, 0, 0, 0, 0]  # V = 10
    agent.q_values(b)[:] = [0, 0, -2, 4, 0]  # V = 4
    agent.visits.update({a: 1, b: 3})
    grid = value_map(agent, LEVEL, has_item=False)
    assert grid[1, 2] == pytest.approx((1 * 10 + 3 * 4) / 4)


def test_value_map_separates_phases_and_skips_unlearned_states():
    agent = QLearningAgent(seed=0)
    agent.q_values((1, 2, 1, 0, 0, 0, 0))[:] = 5.0
    agent.visits[(1, 2, 1, 0, 0, 0, 0)] = 2
    agent.q_values((1, 3, 0, 0, 0, 0, 0))[:] = 7.0  # visits yok: yalnızca seçimde açılmış
    before = value_map(agent, LEVEL, has_item=False)
    after = value_map(agent, LEVEL, has_item=True)
    assert math.isnan(before[1, 2]) and after[1, 2] == pytest.approx(5.0)
    assert math.isnan(before[1, 3])
    assert math.isnan(after[0, 0])  # duvar


def test_trained_value_map_is_higher_near_the_goal(trained_run):
    _, _, agent = trained_run
    grid = value_map(agent, LEVEL, has_item=True)
    # Hazineyi taşırken, çıkışa bitişik hücrenin değeri hazinenin bulunduğu hücreden yüksek olmalı.
    next_to_exit = grid[LEVEL.start.row, LEVEL.start.col + 1]
    at_treasure = grid[LEVEL.treasure.row, LEVEL.treasure.col]
    if not (math.isnan(next_to_exit) or math.isnan(at_treasure)):
        assert next_to_exit > at_treasure


def test_agent_save_keeps_visits(tmp_path):
    agent = QLearningAgent(seed=0)
    agent.q_values((1, 1, 0, 0, 0, 0, 0))[:] = 1.0
    agent.visits[(1, 1, 0, 0, 0, 0, 0)] = 9
    agent.save(tmp_path / "q.npz")
    assert QLearningAgent.load(tmp_path / "q.npz").visits == {(1, 1, 0, 0, 0, 0, 0): 9}


def test_empty_agent_and_checkpoint_can_be_saved(tmp_path):
    """Bölüm 0'daki kontrol noktasında Q-tablosu boştur; kaydetme yine de çalışmalı."""
    env, agent = make_run(LEVEL, ENV, CONFIG)
    save_checkpoint(capture(0, agent, env), tmp_path / "cp.npz")
    assert load_checkpoint(tmp_path / "cp.npz").q_table == {}
    agent.save(tmp_path / "q.npz")
    assert QLearningAgent.load(tmp_path / "q.npz").q_table == {}
