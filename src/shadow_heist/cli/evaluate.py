"""Kaydedilmiş bir Q-tablosunu karşılaştırma ajanlarıyla birlikte değerlendirir.

Kullanım:
    python -m shadow_heist.cli.evaluate --run level_02_seed0
    python -m shadow_heist.cli.evaluate --model models/level_01_seed0/q_final.npz --level level_01

`--run` ile seviye ve gardiyan ayarı eğitimin `run.json`'ından okunur ve sonuç eğitim klasörüne
`evaluation.json` olarak kaydedilir (arayüz ajanın başarı oranını oradan gösterir).
"""

import argparse
import sys

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.agents.shortest_path_agent import ShortestPathAgent
from shadow_heist.config import EnvConfig
from shadow_heist.env.grid_map import load_level
from shadow_heist.env.stealth_env import StealthEnv
from shadow_heist.training.evaluator import EVAL_SEED, evaluate
from shadow_heist.training.run_files import MODELS_DIR, RunFiles


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Eğitilmiş ajanı değerlendir")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--run", help="models/ altındaki eğitim klasörünün adı (sonuç kaydedilir)")
    source.add_argument("--model", help="Q-tablosu dosyası (sonuç yalnızca yazdırılır)")
    parser.add_argument("--level", default="level_01")
    parser.add_argument("--episodes", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=EVAL_SEED)
    parser.add_argument("--no-guard", action="store_true")
    args = parser.parse_args()

    files = None
    if args.run:
        files = RunFiles(MODELS_DIR / args.run)
        info = files.load_info()
        level, env_config, model = info.level, info.env_config, files.model_path
    else:
        env_config = EnvConfig(guard_enabled=not args.no_guard)
        level, model = args.level, args.model

    grid = load_level(level)
    env = StealthEnv(grid, env_config)
    agents = (QLearningAgent.load(model, seed=0), ShortestPathAgent(grid), RandomAgent(seed=0))
    print(f"{level}, {args.episodes} bölüm, keşif kapalı:")
    reports = []
    for agent in agents:
        reports.append(evaluate(env, agent, episodes=args.episodes, seed=args.seed))
        print("  " + reports[-1].summary())
    if files is not None:
        files.save_evaluation(reports, seed=args.seed)
        print(f"Kaydedildi: {files.evaluation_path}")


if __name__ == "__main__":
    main()
