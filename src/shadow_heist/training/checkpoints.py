"""Eğitim sırasında periyodik kontrol noktaları.

Bir kontrol noktası, bir bölüm BAŞLAMADAN hemen önceki eğitim durumunun tam kopyasıdır:
Q-tablosu, ziyaret sayıları ve iki rastgele sayı üretecinin (ortam ve ajan) iç durumu.
Bu üçü bilinirse, o bölümden itibaren eğitim birebir aynı şekilde yeniden oynatılabilir;
çünkü sözde-rastgele üreteçler aynı iç durumdan hep aynı sayı dizisini üretir.

Dosya biçimi `.npz`'dir; üreteç durumları JSON metni olarak saklanır (pickle kullanılmaz).
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.env.actions import NUM_ACTIONS
from shadow_heist.env.state_encoder import STATE_SIZE, StateKey
from shadow_heist.env.stealth_env import StealthEnv


@dataclass(frozen=True)
class Checkpoint:
    episode: int  # Bu bölüm başlamadan önceki durum.
    q_table: dict[StateKey, np.ndarray]
    visits: dict[StateKey, int]
    agent_rng_state: dict
    env_rng_state: dict


def capture(episode: int, agent: QLearningAgent, env: StealthEnv) -> Checkpoint:
    """Eğitimin anlık görüntüsü. Diziler kopyalanır; eğitim devam ettikçe değişmezler."""
    return Checkpoint(
        episode=episode,
        q_table={state: values.copy() for state, values in agent.q_table.items()},
        visits=dict(agent.visits),
        agent_rng_state=agent.rng.bit_generator.state,
        env_rng_state=env.rng.bit_generator.state,
    )


def restore(checkpoint: Checkpoint, agent: QLearningAgent, env: StealthEnv) -> None:
    agent.q_table = {state: values.copy() for state, values in checkpoint.q_table.items()}
    agent.visits = dict(checkpoint.visits)
    agent.rng.bit_generator.state = checkpoint.agent_rng_state
    env.rng.bit_generator.state = checkpoint.env_rng_state


def save_checkpoint(checkpoint: Checkpoint, path: Path) -> None:
    states = list(checkpoint.q_table)
    np.savez_compressed(
        path,
        episode=checkpoint.episode,
        states=np.array(states, dtype=np.int16).reshape(len(states), STATE_SIZE),
        values=np.array([checkpoint.q_table[s] for s in states]).reshape(len(states), NUM_ACTIONS),
        visits=np.array([checkpoint.visits.get(s, 0) for s in states], dtype=np.int64),
        rng_states=np.array(json.dumps([checkpoint.agent_rng_state, checkpoint.env_rng_state])),
    )


def load_checkpoint(path: Path) -> Checkpoint:
    with np.load(path, allow_pickle=False) as data:
        q_table: dict[StateKey, np.ndarray] = {}
        visits: dict[StateKey, int] = {}
        for state, values, count in zip(
            data["states"], data["values"], data["visits"], strict=True
        ):
            key = tuple(int(x) for x in state)
            q_table[key] = values.astype(float)
            if count:
                visits[key] = int(count)
        agent_state, env_state = json.loads(str(data["rng_states"]))
        return Checkpoint(int(data["episode"]), q_table, visits, agent_state, env_state)


DEFAULT_EVERY = 250  # Bölüm açma süresi ile disk alanı arasındaki denge (bkz. sprint-4a-1.md)


class CheckpointStore:
    """Her `every` bölümde bir kontrol noktası tutar; dizin verilirse diske de yazar."""

    def __init__(self, every: int = DEFAULT_EVERY, directory: Path | None = None) -> None:
        if every <= 0:
            raise ValueError(f"every pozitif olmalı, verilen: {every}")
        self.every = every
        self.directory = directory
        self._memory: dict[int, Checkpoint] = {}
        if directory is not None:
            directory.mkdir(parents=True, exist_ok=True)

    def path_for(self, episode: int) -> Path:
        assert self.directory is not None
        return self.directory / f"ep_{episode:07d}.npz"

    def maybe_save(self, episode: int, agent: QLearningAgent, env: StealthEnv) -> None:
        if episode % self.every:
            return
        checkpoint = capture(episode, agent, env)
        if self.directory is None:
            self._memory[episode] = checkpoint
        else:
            save_checkpoint(checkpoint, self.path_for(episode))

    def latest_at_or_before(self, episode: int) -> Checkpoint:
        """Bölüm N'den önceki en yakın kontrol noktası (N'nin kendisi de olabilir)."""
        start = (episode // self.every) * self.every
        if self.directory is None:
            if start not in self._memory:
                raise KeyError(f"Bölüm {start} için kontrol noktası yok")
            return self._memory[start]
        path = self.path_for(start)
        if not path.exists():
            raise FileNotFoundError(f"Kontrol noktası bulunamadı: {path}")
        return load_checkpoint(path)
