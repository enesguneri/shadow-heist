"""Eğitimdeki her bölümün özetini CSV olarak saklar ve sorgular.

Her bölümü adım adım saklamak yüzlerce MB tutardı; özet ise bölüm başına bir satırdır.
Bir bölümün tam kaydı gerektiğinde `replay` modülü onu kontrol noktasından yeniden üretir.
"""

import csv
from pathlib import Path

from shadow_heist.env.stealth_env import Outcome
from shadow_heist.training.trainer import EpisodeRecord

FIELDS = ["episode", "total_reward", "steps", "outcome", "picked_item", "epsilon"]


def save_history(path: Path, history: list[EpisodeRecord]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        for r in history:
            # repr: kayan noktalı sayılar okunduğunda birebir aynı değere döner.
            row = [r.episode, repr(r.total_reward), r.steps, r.outcome.value]
            writer.writerow([*row, int(r.picked_item), repr(r.epsilon)])


def load_history(path: Path) -> list[EpisodeRecord]:
    with path.open(newline="", encoding="utf-8") as f:
        return [
            EpisodeRecord(
                episode=int(row["episode"]),
                total_reward=float(row["total_reward"]),
                steps=int(row["steps"]),
                outcome=Outcome(row["outcome"]),
                picked_item=bool(int(row["picked_item"])),
                epsilon=float(row["epsilon"]),
            )
            for row in csv.DictReader(f)
        ]


def first_with_outcome(history: list[EpisodeRecord], outcome: Outcome) -> EpisodeRecord | None:
    """Örneğin ilk başarılı kaçışı bulmak için."""
    return next((r for r in history if r.outcome is outcome), None)
