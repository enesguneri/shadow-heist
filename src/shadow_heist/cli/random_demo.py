"""Rastgele ajanı bir seviyede oynatıp özet istatistik yazdırır.

Kullanım:
    python -m shadow_heist.cli.random_demo --level level_01 --episodes 1000 --seed 0
    python -m shadow_heist.cli.random_demo --level level_01 --show   # tek bölümü adım adım izle
"""

import argparse
import sys
from collections import Counter

from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.env.grid_map import load_level
from shadow_heist.env.stealth_env import Outcome, StealthEnv
from shadow_heist.training.rollout import run_episode


def show_episode(env: StealthEnv, agent: RandomAgent, seed: int) -> None:
    observation, _ = env.reset(seed=seed)
    print(env.render_ascii(), "\n")
    done = False
    while not done:
        action = agent.act(observation)
        observation, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        slip = " (kaydı!)" if info["slipped"] else ""
        print(f"Adım {info['step']:>3} | {action.name:<5}{slip} | ödül {reward:+.0f}")
        print(env.render_ascii(), "\n")
    print(f"Sonuç: {info['outcome'].value}")


def main() -> None:
    # Windows konsolu varsayılan olarak UTF-8 değildir; Türkçe karakterler bozulmasın.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Rastgele ajan demosu")
    parser.add_argument("--level", default="level_01")
    parser.add_argument("--episodes", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--show", action="store_true", help="Tek bölümü adım adım göster")
    args = parser.parse_args()

    env = StealthEnv(load_level(args.level), seed=args.seed)
    agent = RandomAgent(seed=args.seed)

    if args.show:
        show_episode(env, agent, seed=args.seed)
        return

    results = [run_episode(env, agent) for _ in range(args.episodes)]
    outcomes = Counter(r.outcome for r in results)
    n = len(results)
    print(f"Seviye: {args.level} | Bölüm: {n} | Seed: {args.seed}")
    print(f"  Kaçış oranı       : {outcomes[Outcome.ESCAPED] / n:.1%}")
    print(f"  Zaman aşımı oranı : {outcomes[Outcome.TIMEOUT] / n:.1%}")
    print(f"  Hazineyi alma     : {sum(r.picked_item for r in results) / n:.1%}")
    print(f"  Ortalama getiri   : {sum(r.total_reward for r in results) / n:.1f}")
    print(f"  Ortalama adım     : {sum(r.steps for r in results) / n:.1f}")


if __name__ == "__main__":
    main()
