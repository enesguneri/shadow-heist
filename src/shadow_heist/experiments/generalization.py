"""Genelleme deneyi (Sprint 6): hangi ajan, hiç görmediği haritada oynayabiliyor?

memorizer  level_02'de eğitilmiş Q-tablosu (mutlak hücre)
table      çok haritada eğitilmiş Q-tablosu (haritadan bağımsız bakış)
dqn        çok haritada eğitilmiş sinir ağı (aynı bakış, aynı haritalar, aynı adım sayısı)
"""

import json
import shutil
from collections.abc import Callable
from dataclasses import asdict, dataclass
from functools import partial
from multiprocessing import Pool
from pathlib import Path

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.agents.shortest_path_agent import ShortestPathAgent
from shadow_heist.config import DQNConfig, TrainConfig
from shadow_heist.env.grid_map import load_level
from shadow_heist.experiments.definitions import EPISODES, SEEDS, RunSpec
from shadow_heist.experiments.runner import default_workers, execute_all, raw_path
from shadow_heist.experiments.summary import mean_std, write_csv
from shadow_heist.training.evaluator import evaluate
from shadow_heist.training.generalization import (
    TEST_MAPS,
    TRAIN_MAPS,
    World,
    evaluate_everywhere,
    mean_success,
    train_dqn,
    train_relative_table,
    worlds,
)
from shadow_heist.training.run_files import DQN_INFO, DQN_WEIGHTS

NAME = "generalization"
SIZE = 12
LEARNERS = ("memorizer", "table", "dqn")
BASELINES = ("shortest-path", "random")
OTHER_SIZES = (8, 16)
CURVE_POINTS = 20


@dataclass(frozen=True)
class Budget:
    steps: int = 1_000_000
    train_maps: int = len(TRAIN_MAPS)
    test_maps: int = len(TEST_MAPS)
    episodes: int = 50  # Test haritası başına değerlendirme bölümü
    curve_episodes: int = 10
    other_maps: int = 10  # Diğer boyutlarda harita sayısı
    memorizer_episodes: int = EPISODES["level_02"]


QUICK = Budget(6_000, 3, 2, episodes=3, curve_episodes=2, other_maps=1, memorizer_episodes=50)


@dataclass(frozen=True)
class GeneralizationSpec:
    method: str
    seed: int
    budget: Budget

    @property
    def key(self) -> str:
        return f"{NAME}-{self.method}-{self.budget.steps}-s{self.seed}"


def memorizer_spec(seed: int, budget: Budget) -> RunSpec:
    """level_02'nin standart Q-Learning eğitimi (5a deneyiyle aynı; varsa yeniden koşulmaz)."""
    return RunSpec("level_02", TrainConfig(episodes=budget.memorizer_episodes, seed=seed))


def weights_path(raw_dir: Path, seed: int = 0, budget: Budget | None = None) -> Path:
    return raw_dir / f"{GeneralizationSpec('dqn', seed, budget or Budget()).key}.npz"


def execute(spec: GeneralizationSpec, raw_dir: Path) -> GeneralizationSpec:
    budget = spec.budget
    tests = worlds(SIZE, TEST_MAPS[: budget.test_maps])
    curve: list[tuple[int, float]] = []
    relative = spec.method != "memorizer"

    def on_progress(agent, step: int) -> None:
        curve.append((step, mean_success(evaluate_everywhere(agent, tests, budget.curve_episodes))))

    config = DQNConfig(steps=budget.steps, seed=spec.seed)
    every = max(1, budget.steps // CURVE_POINTS)
    if spec.method == "memorizer":
        path = raw_path(raw_dir, memorizer_spec(spec.seed, budget))
        agent = QLearningAgent.load(path.with_name(f"{path.stem}-q.npz"), seed=spec.seed)
    else:
        pool = worlds(SIZE, TRAIN_MAPS[: budget.train_maps], seed=spec.seed)
        train = {"dqn": train_dqn, "table": train_relative_table}[spec.method]
        agent = train(config, pool, on_progress=on_progress, progress_every=every)

    def measure(pool: list[World]) -> list[float]:
        reports = evaluate_everywhere(agent, pool, budget.episodes, relative)
        return [r.success_rate for r in reports]

    result = asdict(spec) | {
        "curve": curve,
        "unseen": measure(tests),
        "seen": measure(worlds(SIZE, TRAIN_MAPS[: budget.test_maps])) if relative else [],
        "levels": {name: measure([World(load_level(name))])[0] for name in EPISODES},
        "sizes": {s: measure(worlds(s, range(budget.other_maps))) for s in OTHER_SIZES},
    }
    if spec.method == "dqn":
        agent.save(weights_path(raw_dir, spec.seed, budget))
    path = raw_dir / f"{spec.key}.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(result), encoding="utf-8")
    temporary.replace(path)
    return spec


def run(
    raw_dir: Path,
    out_dir: Path,
    budget: Budget,
    seeds: tuple[int, ...] = SEEDS,
    workers: int | None = None,
    force: bool = False,
    on_done: Callable[[GeneralizationSpec, int, int], None] | None = None,
) -> int:
    raw_dir.mkdir(parents=True, exist_ok=True)
    specs = [GeneralizationSpec(m, s, budget) for m in LEARNERS for s in seeds]
    todo = [s for s in specs if force or not _is_cached(raw_dir, s)]
    execute_all([memorizer_spec(s, budget) for s in seeds], raw_dir, workers=workers)
    todo.sort(key=lambda s: LEARNERS.index(s.method), reverse=True)  # en uzunu (dqn) önce
    if todo:
        with Pool(min(workers or default_workers(), len(todo))) as pool:
            job = partial(execute, raw_dir=raw_dir)
            for count, spec in enumerate(pool.imap_unordered(job, todo), start=1):
                if on_done is not None:
                    on_done(spec, count, len(todo))
    summarize(specs, raw_dir, out_dir, budget)
    return len(todo)


def publish(raw_dir: Path, models_dir: Path, budget: Budget, seed: int = 0) -> None:
    """Deneyin DQN'lerinden birini web arayüzünün kullanacağı yere koyar.

    Test sonucuna göre en iyisi seçilmez; her zaman aynı seed kullanılır.
    """
    result = _load(raw_dir, GeneralizationSpec("dqn", seed, budget))
    models_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(weights_path(raw_dir, seed, budget), models_dir / DQN_WEIGHTS)
    info = {
        "unseen_success": sum(result["unseen"]) / len(result["unseen"]),
        "maps": len(result["unseen"]),
        "episodes": len(result["unseen"]) * budget.episodes,
    }
    (models_dir / DQN_INFO).write_text(json.dumps(info), encoding="utf-8")


def _load(raw_dir: Path, spec: GeneralizationSpec) -> dict:
    return json.loads((raw_dir / f"{spec.key}.json").read_text(encoding="utf-8"))


def _is_cached(raw_dir: Path, spec: GeneralizationSpec) -> bool:
    try:
        return _load(raw_dir, spec)["budget"] == asdict(spec.budget)
    except FileNotFoundError:
        return False


def _baseline(name: str, budget: Budget) -> dict[str, float]:
    """Öğrenmeyen ajanlar: her haritada baştan kurulur."""

    def measure(pool: list[World]) -> float:
        rates = []
        for world in pool:
            grid = world.env.grid_map
            agent = ShortestPathAgent(grid) if name == "shortest-path" else RandomAgent(seed=0)
            rates.append(evaluate(world.env, agent, episodes=budget.episodes).success_rate)
        return sum(rates) / len(rates)

    row = {"unseen": measure(worlds(SIZE, TEST_MAPS[: budget.test_maps]))}
    row |= {level: measure([World(load_level(level))]) for level in EPISODES}
    row |= {f"size_{s}": measure(worlds(s, range(budget.other_maps))) for s in OTHER_SIZES}
    return row


def summarize(
    specs: list[GeneralizationSpec], raw_dir: Path, out_dir: Path, budget: Budget
) -> None:
    runs, curves, maps = [], [], []
    for spec in specs:
        result = _load(raw_dir, spec)
        name = {"method": spec.method, "seed": spec.seed}
        mean = {k: sum(v) / len(v) if v else None for k, v in _groups(result).items()}
        runs.append(name | mean)
        curves += [name | {"step": step, "unseen": rate} for step, rate in result["curve"]]
        maps += [name | {"map": i, "success": r} for i, r in enumerate(result["unseen"])]
    metrics = [k for k in runs[0] if k not in ("method", "seed")]
    summary = []
    for method in dict.fromkeys(r["method"] for r in runs):
        line: dict = {"method": method}
        for metric in metrics:
            mean, std, _ = mean_std(r[metric] for r in runs if r["method"] == method)
            line |= {f"{metric}_mean": mean, f"{metric}_std": std}
        summary.append(line)
    for name in BASELINES:
        row = _baseline(name, budget)
        line = {"method": name}
        for metric in metrics:
            line |= {f"{metric}_mean": row.get(metric), f"{metric}_std": None}
        summary.append(line)
    out_dir.mkdir(parents=True, exist_ok=True)
    tables = {"runs": runs, "summary": summary, "curves": curves, "maps": maps}
    for filename, rows in tables.items():
        write_csv(out_dir / f"{filename}.csv", rows)


def _groups(result: dict) -> dict[str, list[float]]:
    groups = {"unseen": result["unseen"], "seen": result["seen"]}
    groups |= {level: [rate] for level, rate in result["levels"].items()}
    groups |= {f"size_{s}": rates for s, rates in result["sizes"].items()}
    return groups
