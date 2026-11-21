"""Eğitimdeki bir bölümü yeniden üretip adım adım terminalde gösterir.

Kullanım:
    python -m shadow_heist.cli.replay --run models/level_01_seed0 --episode 1234
    python -m shadow_heist.cli.replay --run models/level_01_seed0 --first escaped
"""

import argparse
import sys
from pathlib import Path

from shadow_heist.env.actions import Action, Position
from shadow_heist.env.grid_map import GridMap, load_level
from shadow_heist.env.stealth_env import Outcome
from shadow_heist.training.checkpoints import CheckpointStore
from shadow_heist.training.episode_log import first_with_outcome, load_history
from shadow_heist.training.recorder import Frame
from shadow_heist.training.replay import replay_episode
from shadow_heist.training.run_files import RunFiles


def render(grid: GridMap, frame: Frame) -> str:
    """'@' hırsız, '^>v<' gardiyan, ':' görüş alanı, 'T' alınmamış hazine."""
    vision = set(frame.vision)
    lines = []
    for r, row in enumerate(grid.tiles):
        chars = []
        for c, tile in enumerate(row):
            pos = Position(r, c)
            if frame.guard is not None and pos == frame.guard.position:
                chars.append(frame.guard.facing.arrow)
            elif pos == frame.thief:
                chars.append("@")
            elif pos == grid.start:
                chars.append("E")
            elif pos == grid.treasure and not frame.has_item:
                chars.append("T")
            elif pos in vision:
                chars.append(":")
            else:
                chars.append(tile.value)
        lines.append("".join(chars))
    return "\n".join(lines)


def describe(frame: Frame) -> str:
    if frame.action is None:
        return "Başlangıç"
    kind = "KEŞİF " if frame.explored else "SÖMÜRÜ"
    q = " ".join(f"{a.name[0]}:{v:7.1f}" for a, v in zip(Action, frame.q_values, strict=True))
    notes = [n for n, on in (("kaydı", frame.slipped), ("GÖRÜLDÜ", frame.spotted),
                             ("duyuldu", frame.heard)) if on]  # fmt: skip
    note = f" ({', '.join(notes)})" if notes else ""
    return (
        f"Adım {frame.step:>3} | {kind} {frame.action.name:<5}{note} | ödül {frame.reward:+6.1f}"
        f" | toplam {frame.total_reward:+7.1f}\n          Q: {q}"
    )


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Eğitimdeki bir bölümü yeniden oynat")
    parser.add_argument("--run", required=True, help="Eğitim klasörü, ör. models/level_01_seed0")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--episode", type=int)
    group.add_argument("--first", choices=[o.value for o in Outcome])
    args = parser.parse_args()

    files = RunFiles(Path(args.run))
    info = files.load_info()
    history = load_history(files.history_path)
    if args.first is not None:
        found = first_with_outcome(history, Outcome(args.first))
        if found is None:
            sys.exit(f"Sonucu '{args.first}' olan bölüm yok.")
        episode = found.episode
    else:
        episode = args.episode

    grid = load_level(info.level)
    store = CheckpointStore(every=info.checkpoint_every, directory=files.checkpoint_dir)
    recorded = replay_episode(grid, info.env_config, info.train, store, episode)

    for frame in recorded.frames:
        print(describe(frame))
        print(render(grid, frame), "\n")

    original, again = history[episode], recorded.record
    match = original == again
    summary = f"{again.outcome.value}, {again.steps} adım, getiri {again.total_reward:.1f}"
    print(f"Bölüm {episode}: {summary}")
    print(
        "Eğitimdeki özetle " + ("birebir aynı ✓" if match else f"FARKLI ✗ (orijinal: {original})")
    )


if __name__ == "__main__":
    main()
