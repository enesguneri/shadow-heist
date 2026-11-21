"""Q-Learning ajanını eğitir, kaydeder ve karşılaştırma ajanlarıyla birlikte değerlendirir.

Kullanım:
    python -m shadow_heist.cli.train --level level_01 --episodes 20000 --seed 0
"""

import argparse
import csv
import sys
import time
from collections import deque

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.agents.shortest_path_agent import ShortestPathAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.grid_map import MAPS_DIR, load_level
from shadow_heist.env.stealth_env import Outcome, StealthEnv
from shadow_heist.training.evaluator import evaluate
from shadow_heist.training.trainer import EpisodeRecord, train

ROOT = MAPS_DIR.parent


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
    parser.add_argument("--no-guard", action="store_true", help="Gardiyansız eğit")
    args = parser.parse_args()

    grid = load_level(args.level)
    env_config = EnvConfig(guard_enabled=not args.no_guard)
    config = TrainConfig(episodes=args.episodes, alpha=args.alpha, gamma=args.gamma, seed=args.seed)
    env = StealthEnv(grid, env_config, seed=config.seed)
    agent = QLearningAgent(alpha=config.alpha, gamma=config.gamma, seed=config.seed + 1)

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

    guard_text = "kapalı" if args.no_guard else "açık"
    print(
        f"Eğitim: {args.level}, {config.episodes} bölüm, seed {config.seed}, gardiyan {guard_text}"
    )
    history = train(env, agent, config, on_episode=report)

    suffix = "_noguard" if args.no_guard else ""
    model_path = ROOT / "models" / f"{args.level}{suffix}_seed{config.seed}.npz"
    history_path = ROOT / "results" / f"{args.level}{suffix}_seed{config.seed}_history.csv"
    agent.save(model_path)
    with history_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["episode", "total_reward", "steps", "outcome", "picked_item", "epsilon"])
        for r in history:
            writer.writerow(
                [r.episode, r.total_reward, r.steps, r.outcome.value, int(r.picked_item), r.epsilon]
            )
    print(f"\nModel: {model_path}\nGeçmiş: {history_path}")

    print(f"\nDeğerlendirme ({args.eval_episodes} bölüm, keşif kapalı):")
    for candidate in (agent, ShortestPathAgent(grid), RandomAgent(seed=config.seed)):
        print("  " + evaluate(env, candidate, episodes=args.eval_episodes).summary())


if __name__ == "__main__":
    main()
