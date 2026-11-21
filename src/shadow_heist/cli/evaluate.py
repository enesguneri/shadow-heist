"""Kaydedilmiş bir Q-tablosunu karşılaştırma ajanlarıyla birlikte değerlendirir.

Kullanım:
    python -m shadow_heist.cli.evaluate --model models/level_01_seed0/q_final.npz --level level_01
"""

import argparse
import sys

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.agents.shortest_path_agent import ShortestPathAgent
from shadow_heist.config import EnvConfig
from shadow_heist.env.grid_map import load_level
from shadow_heist.env.stealth_env import StealthEnv
from shadow_heist.training.evaluator import evaluate


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Eğitilmiş ajanı değerlendir")
    parser.add_argument("--model", required=True)
    parser.add_argument("--level", default="level_01")
    parser.add_argument("--episodes", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=10_000)
    parser.add_argument("--no-guard", action="store_true")
    args = parser.parse_args()

    grid = load_level(args.level)
    env = StealthEnv(grid, EnvConfig(guard_enabled=not args.no_guard))
    agents = (QLearningAgent.load(args.model, seed=0), ShortestPathAgent(grid), RandomAgent(seed=0))
    print(f"{args.level}, {args.episodes} bölüm, keşif kapalı:")
    for agent in agents:
        print("  " + evaluate(env, agent, episodes=args.episodes, seed=args.seed).summary())


if __name__ == "__main__":
    main()
