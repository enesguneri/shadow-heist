"""Q-Learning ajanını eğitir, kaydeder ve karşılaştırma ajanlarıyla birlikte değerlendirir.

Kullanım:
    python -m shadow_heist.cli.train --level level_01 --episodes 20000 --seed 0

Çıktılar `models/<seviye>_seed<tohum>/` klasörüne yazılır (bkz. `training/run_files.py`).
"""

import argparse
import sys
import time
from collections import deque

from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.agents.shortest_path_agent import ShortestPathAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.grid_map import load_level
from shadow_heist.env.stealth_env import Outcome
from shadow_heist.training.checkpoints import DEFAULT_EVERY, CheckpointStore
from shadow_heist.training.episode_log import save_history
from shadow_heist.training.evaluator import EVAL_SEED, evaluate
from shadow_heist.training.run_files import RunFiles, RunInfo
from shadow_heist.training.trainer import EpisodeRecord, make_run, train


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Q-Learning eğitimi")
    parser.add_argument("--level", default="level_01")
    parser.add_argument("--episodes", type=int, default=20_000)
    parser.add_argument("--alpha", type=float, default=0.1)
    parser.add_argument("--gamma", type=float, default=0.98)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--eval-episodes", type=int, default=1000)
    parser.add_argument("--report-every", type=int, default=1000)
    parser.add_argument("--checkpoint-every", type=int, default=DEFAULT_EVERY)
    parser.add_argument("--no-guard", action="store_true", help="Gardiyansız eğit")
    args = parser.parse_args()

    grid = load_level(args.level)
    env_config = EnvConfig(guard_enabled=not args.no_guard)
    config = TrainConfig(episodes=args.episodes, alpha=args.alpha, gamma=args.gamma, seed=args.seed)
    env, agent = make_run(grid, env_config, config)

    files = RunFiles.for_run(args.level, config.seed, env_config.guard_enabled)
    files.save_info(RunInfo(args.level, env_config.guard_enabled, config, args.checkpoint_every))
    store = CheckpointStore(every=args.checkpoint_every, directory=files.checkpoint_dir)

    window: deque[EpisodeRecord] = deque(maxlen=args.report_every)
    started = time.perf_counter()

    def report(record: EpisodeRecord) -> None:
        window.append(record)
        if (record.episode + 1) % args.report_every:
            return
        n = len(window)
        escaped = sum(r.outcome is Outcome.ESCAPED for r in window) / n
        detected = sum(r.outcome in (Outcome.DETECTED, Outcome.CAUGHT) for r in window) / n
        mean_return = sum(r.total_reward for r in window) / n
        print(
            f"bölüm {record.episode + 1:>7} | ε {record.epsilon:.3f} | kaçış {escaped:6.1%}"
            f" | tespit {detected:6.1%} | getiri {mean_return:8.1f}"
            f" | durum {len(agent.q_table):>6} | {time.perf_counter() - started:6.1f} sn"
        )

    guard_text = "açık" if env_config.guard_enabled else "kapalı"
    print(
        f"Eğitim: {args.level}, {config.episodes} bölüm, seed {config.seed}, gardiyan {guard_text}"
    )
    history = train(env, agent, config, on_episode=report, checkpoints=store)

    agent.save(files.model_path)
    save_history(files.history_path, history)
    print(f"\nÇıktı klasörü: {files.directory}")

    print(f"\nDeğerlendirme ({args.eval_episodes} bölüm, keşif kapalı):")
    reports = []
    for candidate in (agent, ShortestPathAgent(grid), RandomAgent(seed=config.seed)):
        reports.append(evaluate(env, candidate, episodes=args.eval_episodes))
        print("  " + reports[-1].summary())
    files.save_evaluation(reports, seed=EVAL_SEED)


if __name__ == "__main__":
    main()
