"""Trained agent ve Human modlarının sunucu tarafı (Sprint 4a-2, kararlar 4.1–4.6).

- **Ajan oynatma** durumsuzdur: (eğitim, ajan, seed) üçlüsü her zaman aynı bölümü verir. Ortamın da
  ajanın da üreteci aynı seed ile kurulur; bu yüzden istek tekrarlandığında kareler birebir aynıdır.
- **İnsan oyunu** durumludur: ortam sunucuda yaşar, tarayıcı yalnızca tuşa basılan eylemi gönderir.
  Oyunun kuralları (kayma dahil) böylece yalnızca Python'da kalır. Oyunlar bellekte tutulur, diske
  yazılmaz; en eski oyun, sayı sınırı aşılınca silinir.

Bu modül HTTP bilmez; uç noktalar `app.py`'dedir.
"""

import threading
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from shadow_heist.agents.base_agent import Agent
from shadow_heist.agents.dqn_agent import DQNAgent
from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.agents.shortest_path_agent import ShortestPathAgent
from shadow_heist.env.actions import NUM_ACTIONS, Action
from shadow_heist.env.grid_map import GridMap
from shadow_heist.env.map_knowledge import MapKnowledge
from shadow_heist.env.stealth_env import Observation, StealthEnv
from shadow_heist.server.protocol import AdviceView
from shadow_heist.server.runs import ACTION_NAMES, Run
from shadow_heist.training.recorder import (
    Frame,
    FrameRecorder,
    RecordedPlay,
    known_q_values,
    record_play,
)

MAX_GAMES = 32  # Bellekte aynı anda tutulan insan oyunu sayısı


class GameNotFound(LookupError):
    """Böyle bir insan oyunu yok (hiç açılmadı ya da sınır aşılınca silindi)."""


class DqnMissing(LookupError):
    """Kayıtlı bir DQN yok (genelleme deneyi henüz koşulmadı)."""


class GameOver(RuntimeError):
    """Bitmiş bir oyunda hamle yapılmak istendi."""


# ------------------------------------------------------------------ ajan oynatma
def make_agent(name: str, run: Run, seed: int, grid: GridMap, dqn_path: Path) -> Agent:
    """Ajan seçicideki adı (karar 4.2) gerçek ajana çevirir; üreteçler `seed` ile kurulur.

    `grid`: oynanacak harita. Q-learning başka bir haritada da kendi eğitiminin tablosunu kullanır;
    oradaki durumları tanımadığı için iyi oynaması beklenmez (Sprint 6'nın gösterdiği şey).
    """
    if name == "q-learning":
        return QLearningAgent.load(run.files.model_path, seed=seed)
    if name == "shortest-path":
        return ShortestPathAgent(grid)
    if name == "dqn":
        if not dqn_path.exists():
            raise DqnMissing(name)
        agent = DQNAgent.load(dqn_path)
        agent.enter(MapKnowledge(grid))
        return agent
    if name == "random":
        return RandomAgent(seed=seed)
    raise ValueError(f"Bilinmeyen ajan: {name}")


def play(
    run: Run,
    agent_name: str,
    seed: int,
    dqn_path: Path,
    grid: GridMap | None = None,
    agent: Agent | None = None,
) -> RecordedPlay:
    """Seçilen ajanı `seed` tohumlu bir bölümde keşif kapalıyken oynatır (karar 4.1, 4.3).

    `grid` verilirse eğitimin haritası yerine o haritada, standart kurallarla oynanır.
    `agent` verilirse adı yerine o ajan oynar (Sprint 4e: eğitimin bir anındaki Q-tablosu).
    """
    env = StealthEnv(run.grid, run.info.env_config) if grid is None else StealthEnv(grid)
    if agent is None:
        agent = make_agent(agent_name, run, seed, env.grid_map, dqn_path)
    return record_play(env, agent, seed)


def advice(agent: QLearningAgent, observation: Observation) -> AdviceView:
    """Eğitilmiş ajanın bu durumda bakacağı Q-değerleri ve seçeceği eylem(ler) (karar 4.5)."""
    known = known_q_values(agent, observation)
    values = known if known is not None else np.zeros(NUM_ACTIONS)
    best = np.flatnonzero(values == values.max())
    return AdviceView(
        actions=ACTION_NAMES,
        q_values=[float(v) for v in values],
        best=[ACTION_NAMES[i] for i in best],
        known=known is not None,
    )


# ------------------------------------------------------------------ insan oyunları
@dataclass
class HumanGame:
    id: str
    run_id: str
    seed: int
    recorder: FrameRecorder
    agent: QLearningAgent  # Tavsiye için eğitilmiş ajan
    lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def last_frame(self) -> Frame:
        return self.recorder.frames[-1]

    def advice(self) -> AdviceView | None:
        """Bölüm bittiyse verilecek bir karar kalmadığı için tavsiye de yoktur."""
        return None if self.recorder.done else advice(self.agent, self.recorder.observation)


class HumanGames:
    """Bellekteki insan oyunları. Uç noktalar ayrı iş parçacıklarında çalıştığı için kilitlidir."""

    def __init__(self, max_games: int = MAX_GAMES) -> None:
        self.max_games = max_games
        self._games: OrderedDict[str, HumanGame] = OrderedDict()
        self._lock = threading.Lock()

    def new(self, run: Run, seed: int) -> HumanGame:
        env = StealthEnv(run.grid, run.info.env_config)
        observation, _ = env.reset(seed=seed)
        game = HumanGame(
            id=uuid.uuid4().hex,
            run_id=run.id,
            seed=seed,
            recorder=FrameRecorder(env, observation),
            agent=QLearningAgent.load(run.files.model_path, seed=seed),
        )
        with self._lock:
            self._games[game.id] = game
            while len(self._games) > self.max_games:
                self._games.popitem(last=False)  # En eski oyun silinir
        return game

    def get(self, game_id: str) -> HumanGame:
        with self._lock:
            game = self._games.get(game_id)
        if game is None:
            raise GameNotFound(game_id)
        return game

    def step(self, game_id: str, action: Action) -> HumanGame:
        """İnsanın hamlesini uygular. Ajanla aynı kurallar: kayma ve gardiyanın sırası dahil."""
        game = self.get(game_id)
        with game.lock:  # Aynı oyuna arka arkaya gelen iki tuş sırayla işlenir
            if game.recorder.done:
                raise GameOver(game_id)
            game.recorder.step(action, np.empty(0))
        return game
