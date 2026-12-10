"""Sprint 5: deney tanımları, çalıştırıcı, özet istatistikler ve grafikler."""

import json
from dataclasses import replace

import numpy as np
import pytest

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.grid_map import MAPS_DIR, GridMap, load_level
from shadow_heist.env.state_encoder import encode, encode_exact
from shadow_heist.env.stealth_env import Outcome
from shadow_heist.experiments.definitions import (
    EXPERIMENTS,
    SEEDS,
    Experiment,
    RunSpec,
    Variant,
    quick,
)
from shadow_heist.experiments.runner import (
    ESCAPED,
    OUTCOMES,
    RunResult,
    execute,
    execute_all,
    is_cached,
    load_run,
    possible_states,
)
from shadow_heist.experiments.scale_maps import MAP_NUMBERS, SIZES, generate, level_name
from shadow_heist.experiments.summary import (
    episodes_to_target,
    mean_std,
    read_csv,
    rolling_mean,
    run_metrics,
    summarize,
)
from shadow_heist.training.trainer import make_run, train
from shadow_heist.viz.plots import plot_experiment

SPEC = RunSpec("level_01", TrainConfig(episodes=60, seed=3))
CAUGHT = OUTCOMES.index(Outcome.CAUGHT)


# ---------------------------------------------------------------- tanımlar
def test_every_experiment_uses_five_seeds_and_known_levels():
    assert len(SEEDS) == 5
    for experiment in EXPERIMENTS.values():
        for variant in experiment.variants:
            load_level(variant.spec.level)
            assert [s.config.seed for s in variant.runs(SEEDS)] == list(SEEDS)


def test_hyperparameters_change_one_value_at_a_time():
    """Her varyant, varsayılan ayarlardan en fazla bir alanda (ve level_01'de) ayrılır."""
    default = TrainConfig()
    for v in EXPERIMENTS["hyperparameters"].variants:
        assert v.spec.level == "level_01"
        changed = [
            f
            for f in ("episodes", "alpha", "gamma", "epsilon_decay_fraction", "epsilon_end")
            if getattr(v.spec.config, f) != getattr(default, f)
        ]
        assert changed in ([], [v.group])


def test_different_settings_never_share_a_raw_file():
    """Aynı ad yalnızca aynı ayarlara verilir; yoksa bir eğitim ötekinin kaydını okurdu."""
    specs = [s for e in EXPERIMENTS.values() for v in e.variants for s in v.runs(SEEDS)]
    assert len({s.key for s in specs}) == len(set(specs))


# ------------------------------------------------------------- çalıştırıcı
def test_run_matches_the_train_command(tmp_path):
    """Deneylerdeki Q-learning, `train` komutuyla birebir aynı özetleri ve tabloyu üretmeli."""
    execute(SPEC, tmp_path, eval_episodes=5)
    run = load_run(tmp_path, SPEC)
    env, agent = make_run(load_level("level_01"), EnvConfig(), SPEC.config)
    history = train(env, agent, SPEC.config)
    assert [OUTCOMES[i] for i in run.outcome] == [r.outcome for r in history]
    assert run.steps.tolist() == [r.steps for r in history]
    np.testing.assert_allclose(run.total_reward, [r.total_reward for r in history])
    assert run.meta["states_visited"] == sum(1 for n in agent.visits.values() if n)
    saved = QLearningAgent.load(tmp_path / f"{SPEC.key}-q.npz")
    # Değerlendirme yeni (sıfır) satırlar açabilir; öğrenilmiş satırlar aynı kalmalı.
    for state in agent.visits:
        np.testing.assert_array_equal(saved.q_table[state], agent.q_table[state])


@pytest.mark.parametrize(
    ("algorithm", "encoding"), [("sarsa", "bucketed"), ("q-learning", "exact")]
)
def test_other_variants_run_and_stay_inside_the_possible_states(tmp_path, algorithm, encoding):
    spec = replace(SPEC, algorithm=algorithm, encoding=encoding)
    execute(spec, tmp_path, eval_episodes=5)
    meta = load_run(tmp_path, spec).meta
    assert 0 < meta["states_visited"] <= meta["states_possible"]


def test_finished_runs_are_reused_only_for_identical_settings(tmp_path):
    assert execute_all([SPEC, SPEC], tmp_path, eval_episodes=5, workers=1) == 1  # tekrar yok
    assert execute_all([SPEC], tmp_path, eval_episodes=5, workers=1) == 0
    assert is_cached(tmp_path, SPEC, 5)
    assert not is_cached(tmp_path, SPEC, 6)  # başka değerlendirme uzunluğu
    assert not is_cached(tmp_path, replace(SPEC, algorithm="sarsa"), 5)
    assert execute_all([SPEC], tmp_path, eval_episodes=5, workers=1, force=True) == 1


def test_visited_states_are_all_possible_states():
    """Payda, gerçekte yaşanan her durumu kapsamalı; yoksa kapsama oranı yanlış çıkar."""
    for encoder in (encode, encode_exact):
        env, agent = make_run(load_level("level_01"), EnvConfig(), SPEC.config)
        agent.encoder = encoder
        train(env, agent, SPEC.config)
        assert set(agent.visits) <= possible_states(load_level("level_01"), encoder)


def test_possible_states_hand_count():
    """Gardiyansız 3 hücre: (hazinesiz: 2 hücre) + (hazineyle: 2 hücre) = 4 durum."""
    grid = GridMap.from_string("#####\n#E.T#\n#####")
    assert len(possible_states(grid, encode)) == 4


# ------------------------------------------------------------------- özetler
def test_old_cached_runs_without_the_guard_field_are_still_valid(tmp_path):
    """Alan sonradan eklendi; eski kayıtlar gardiyanlıydı ve yeniden koşulmamalı."""
    execute(SPEC, tmp_path, eval_episodes=5)
    path = tmp_path / f"{SPEC.key}.npz"
    with np.load(path) as data:
        arrays = {k: data[k] for k in data.files}
    meta = json.loads(str(arrays.pop("meta")))
    del meta["spec"]["guard_enabled"]
    np.savez_compressed(path, **arrays, meta=json.dumps(meta))
    assert is_cached(tmp_path, SPEC, 5)
    assert not is_cached(tmp_path, replace(SPEC, guard_enabled=False), 5)


# ------------------------------------------------------- ölçeklenme haritaları
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("number", MAP_NUMBERS)
def test_scale_maps_match_the_generator_and_follow_the_rules(size, number):
    grid = load_level(level_name(size, number))  # geçersiz harita burada hata verir
    text = (MAPS_DIR / f"{level_name(size, number)}.txt").read_text(encoding="utf-8")
    assert text == generate(size, number)
    n = size - 2
    assert (grid.width, grid.height) == (size, size)
    assert grid.start == (1, 1) and grid.treasure == (n, n) and len(grid.waypoints) == 4
    cells = grid.walkable_positions()
    assert len(grid.reachable_from(grid.start)) == len(cells)
    assert 1 - len(cells) / n**2 == pytest.approx(0.18, abs=0.02)
    assert sum(grid.is_shadow(p) for p in cells) / len(cells) == pytest.approx(0.18, abs=0.02)


def test_scaling_uses_one_map_per_seed_and_one_budget_per_condition():
    variants = EXPERIMENTS["scaling"].variants
    for variant in variants:
        assert len({s.level for s in variant.runs(SEEDS)}) == len(SEEDS)
    for group in ("guard", "no_guard"):
        assert len({v.spec.config.episodes for v in variants if v.group == group}) == 1


def test_no_guard_run_never_meets_the_guard(tmp_path):
    spec = replace(SPEC, guard_enabled=False)
    execute(spec, tmp_path, eval_episodes=5)
    run = load_run(tmp_path, spec)
    assert {OUTCOMES[i] for i in run.outcome} <= {Outcome.ESCAPED, Outcome.TIMEOUT}
    grid = load_level("level_01")
    # (hazinesiz + hazineyle) her hücre; hazine ve çıkıştaki birer imkânsız durum düşer.
    assert run.meta["states_possible"] == 2 * len(grid.walkable_positions()) - 2


# ------------------------------------------------------------------- özetler (hesaplar)
def test_rolling_mean():
    np.testing.assert_allclose(rolling_mean(np.array([1, 0, 1, 1]), 2), [0.5, 0.5, 1.0])
    assert rolling_mean(np.array([1]), 2).size == 0


def test_episodes_to_target_counts_completed_episodes():
    outcome = np.array([CAUGHT] * 10 + [ESCAPED] * 10)
    # Pencere 5, hedef %80: son 5 bölümün 4'ü kaçış → 14. bölüm tamamlandığında.
    assert episodes_to_target(outcome, 0.8, 5) == 14
    assert episodes_to_target(outcome[:13], 0.8, 5) is None


def test_mean_std_uses_the_sample_deviation_and_skips_missing_values():
    mean, std, n = mean_std([1.0, None, 3.0])
    assert (mean, n) == (2.0, 2)
    assert std == pytest.approx(2**0.5)
    assert mean_std([None]) == (None, None, 0)
    assert mean_std([4.0]) == (4.0, None, 1)


def test_run_metrics_hand_computed():
    outcome = np.array([CAUGHT] * 500 + [ESCAPED] * 500, dtype=np.int8)
    run = RunResult(
        outcome,
        np.where(outcome == ESCAPED, 200.0, -200.0),
        np.full(1000, 10),
        np.arange(1, 1001) / 100,
        {
            "states_visited": 30,
            "states_possible": 120,
            "evaluation": {
                "success_rate": 0.9, "detection_rate": 0.1, "timeout_rate": 0.0,
                "mean_return": 1.0, "mean_steps": 20.0,
            },
        },
    )  # fmt: skip
    m = run_metrics(run)
    assert m["first_escape"] == 500
    assert m["episodes_to_80"] == 900  # son 500 bölümün 400'ü kaçış
    assert m["env_steps_to_80"] == 9000 and m["cpu_seconds_to_80"] == pytest.approx(9.0)
    assert m["train_success_end"] == 0.5 and m["train_return_end"] == 0.0
    assert m["coverage"] == 0.25


# ---------------------------------------------------- uçtan uca (kısa eğitim)
@pytest.mark.parametrize("name", list(EXPERIMENTS))
def test_summary_and_plots_end_to_end(tmp_path, name):
    full = EXPERIMENTS[name]
    experiment = quick(full, episodes=520)
    # Her varyant için aynı kısa eğitim kopyalanır: burada yalnızca boru hattı denenir.
    source = tmp_path / "source"
    short = RunSpec("level_01", TrainConfig(episodes=520))
    execute(short, source, eval_episodes=5)
    raw = tmp_path / "raw"
    raw.mkdir()
    for variant in experiment.variants:
        for spec in variant.runs((0, 1)):
            for suffix in (".npz", "-q.npz"):
                data = (source / f"{short.key}{suffix}").read_bytes()
                (raw / f"{spec.key}{suffix}").write_bytes(data)

    out = tmp_path / name
    summarize(experiment, (0, 1), raw, out)
    assert len(read_csv(out / "runs.csv")) == 2 * len(experiment.variants)
    summary = read_csv(out / "summary.csv")
    assert [r["variant"] for r in summary] == [v.label for v in experiment.variants]
    assert all(float(r["eval_success_std"]) == 0.0 for r in summary)  # iki kopya aynı
    for path in plot_experiment(experiment, out, raw):
        assert path.stat().st_size > 10_000


def test_single_seed_summary_has_no_deviation(tmp_path):
    experiment = Experiment("algorithms", (Variant("level_01", "q-learning", SPEC),))
    execute(SPEC, tmp_path, eval_episodes=5)
    summarize(experiment, (3,), tmp_path, tmp_path / "out")
    assert read_csv(tmp_path / "out" / "summary.csv")[0]["eval_success_std"] == ""
