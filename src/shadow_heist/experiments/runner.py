"""Tek bir eğitimi koşar ve ham kaydını saklar; birden çok eğitimi paralel koşar.

Her eğitim kendi tohumuyla, ayrı bir süreçte (process) koşar. Süreçler bellek paylaşmadığı için
paralellik sonuçları etkilemez; yalnızca süre ölçümleri kalabalıktan etkilenir.
"""

import json
import os
import time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.agents.sarsa_agent import SarsaAgent
from shadow_heist.config import EnvConfig
from shadow_heist.env.actions import Direction
from shadow_heist.env.grid_map import GridMap, load_level
from shadow_heist.env.guard import GuardMode, GuardView
from shadow_heist.env.state_encoder import StateKey, encode, encode_exact
from shadow_heist.env.stealth_env import Observation, Outcome, StealthEnv
from shadow_heist.experiments.definitions import RunSpec
from shadow_heist.training.evaluator import evaluate
from shadow_heist.training.sarsa import run_sarsa_episode
from shadow_heist.training.trainer import run_training_episode

RESULTS_DIR = Path(__file__).resolve().parents[3] / "results"
EVAL_EPISODES = 1000
OUTCOMES = list(Outcome)  # Ham kayıtta sonuçlar bu listedeki sırayla (tamsayı) saklanır.
ESCAPED = OUTCOMES.index(Outcome.ESCAPED)

ALGORITHMS = {
    "q-learning": (QLearningAgent, run_training_episode),
    "sarsa": (SarsaAgent, run_sarsa_episode),
}
ENCODERS = {"bucketed": encode, "exact": encode_exact}


@dataclass(frozen=True)
class RunResult:
    """Bir eğitimin ham kaydı: bölüm başına diziler ve tek sayılık ölçümler (`meta`)."""

    outcome: np.ndarray
    total_reward: np.ndarray
    steps: np.ndarray
    cpu_seconds: np.ndarray  # Bölüm bittiğinde harcanmış toplam işlemci süresi.
    meta: dict


def possible_states(
    grid_map: GridMap, encoder: Callable, guard_enabled: bool = True
) -> set[StateKey]:
    """Karar verilebilecek tüm durumlar (kapsama oranının paydası).

    Bölümün bittiği (aynı hücre, hazineyle çıkışta) ve oluşamayacak (hazine hücresinde hazinesiz)
    durumlar sayılmaz. Gardiyanın gerçekten oraya gidip gitmeyeceğine bakılmadığı için bu bir
    üst sınırdır.
    """
    cells = grid_map.reachable_from(grid_map.start)
    guards: list[GuardView | None] = [None]
    if guard_enabled and grid_map.guard_start is not None:
        guards = [
            GuardView(cell, facing, mode, 0)
            for cell in grid_map.reachable_from(grid_map.guard_start)
            for facing in Direction
            for mode in GuardMode
        ]
    return {
        encoder(Observation(thief, has_item, guard))
        for thief in cells
        for has_item in (False, True)
        if thief != (grid_map.start if has_item else grid_map.treasure)
        for guard in guards
        if guard is None or guard.position != thief
    }


def _identity(spec: RunSpec, eval_episodes: int) -> dict:
    return {"spec": asdict(spec), "eval_episodes": eval_episodes}


def raw_path(raw_dir: Path, spec: RunSpec) -> Path:
    return raw_dir / f"{spec.key}.npz"


def load_run(raw_dir: Path, spec: RunSpec) -> RunResult:
    with np.load(raw_path(raw_dir, spec), allow_pickle=False) as data:
        return RunResult(
            data["outcome"],
            data["total_reward"],
            data["steps"],
            data["cpu_seconds"],
            json.loads(str(data["meta"])),
        )


def is_cached(raw_dir: Path, spec: RunSpec, eval_episodes: int) -> bool:
    """Bu ayarlarla yapılmış bir eğitim diskte var mı?

    Yalnızca ayarlara bakar; kod değiştiyse `--force` ile yeniden koşulmalıdır.
    """
    if not raw_path(raw_dir, spec).exists():
        return False
    meta = load_run(raw_dir, spec).meta
    # Bu alan eklenmeden önceki kayıtların hepsi gardiyanlıydı.
    meta["spec"].setdefault("guard_enabled", True)
    return all(meta.get(k) == v for k, v in _identity(spec, eval_episodes).items())


def execute(spec: RunSpec, raw_dir: Path, eval_episodes: int = EVAL_EPISODES) -> RunSpec:
    """Eğitir, değerlendirir, ham kaydı ve Q-tablosunu yazar."""
    grid, config = load_level(spec.level), spec.config
    encoder = ENCODERS[spec.encoding]
    agent_class, run_one = ALGORITHMS[spec.algorithm]
    # Tohumlar `trainer.make_run` ile aynı: q-learning sonuçları `train` komutuyla birebir aynı.
    env_config = EnvConfig(guard_enabled=spec.guard_enabled)
    env = StealthEnv(grid, env_config, seed=config.seed)
    agent = agent_class(
        alpha=config.alpha, gamma=config.gamma, seed=config.seed + 1, encoder=encoder
    )

    outcome = np.zeros(config.episodes, dtype=np.int8)
    total_reward = np.zeros(config.episodes, dtype=np.float32)
    steps = np.zeros(config.episodes, dtype=np.int16)
    cpu_seconds = np.zeros(config.episodes, dtype=np.float32)
    started = time.process_time()
    for k in range(config.episodes):
        record = run_one(env, agent, k, config)
        outcome[k] = OUTCOMES.index(record.outcome)
        total_reward[k] = record.total_reward
        steps[k] = record.steps
        cpu_seconds[k] = time.process_time() - started

    states_visited = sum(1 for n in agent.visits.values() if n > 0)
    raw_dir.mkdir(parents=True, exist_ok=True)
    agent.save(raw_dir / f"{spec.key}-q.npz")
    meta = _identity(spec, eval_episodes) | {
        "states_visited": states_visited,
        "states_possible": len(possible_states(grid, encoder, spec.guard_enabled)),
        "evaluation": asdict(evaluate(env, agent, episodes=eval_episodes)),
    }
    # Önce geçici dosya: yarıda kesilen bir yazma, bitmiş bir eğitim gibi görünmesin.
    path = raw_path(raw_dir, spec)
    temporary = path.with_name(f"{spec.key}.tmp.npz")
    np.savez_compressed(
        temporary,
        outcome=outcome,
        total_reward=total_reward,
        steps=steps,
        cpu_seconds=cpu_seconds,
        meta=json.dumps(meta),
    )
    temporary.replace(path)
    return spec


def default_workers() -> int:
    return max(1, (os.cpu_count() or 2) - 2)


def execute_all(
    specs: Iterable[RunSpec],
    raw_dir: Path,
    eval_episodes: int = EVAL_EPISODES,
    workers: int | None = None,
    force: bool = False,
    on_done: Callable[[RunSpec, int, int], None] | None = None,
) -> int:
    """Eksik eğitimleri paralel koşar; koşulan eğitim sayısını döndürür."""
    unique = {spec.key: spec for spec in specs}.values()
    todo = [s for s in unique if force or not is_cached(raw_dir, s, eval_episodes)]
    # Uzun eğitimler önce: sonda tek bir uzun eğitimin beklenmesini önler.
    todo.sort(key=lambda s: s.config.episodes, reverse=True)
    if not todo:
        return 0
    job = partial(execute, raw_dir=raw_dir, eval_episodes=eval_episodes)
    with Pool(min(workers or default_workers(), len(todo))) as pool:
        for count, spec in enumerate(pool.imap_unordered(job, todo), start=1):
            if on_done is not None:
                on_done(spec, count, len(todo))
    return len(todo)
