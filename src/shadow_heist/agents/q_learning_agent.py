"""Tablo tabanlı Q-Learning ajanı (Watkins & Dayan, 1992).

Güncelleme kuralı:

    Q(s, a) ← Q(s, a) + α · [ r + γ · max_a' Q(s', a') − Q(s, a) ]
                             └──────── hedef ────────┘
                            └─────────────── TD hatası ──────────────┘

Bölüm gerçekten bittiyse (terminated) sonraki durum yoktur ve hedef sadece r'dir.
Bölüm süre sınırıyla kesildiyse (truncated) oyun aslında bitmemiştir; hedefte
max_a' Q(s', a') kullanılmaya devam edilir.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from shadow_heist.agents.base_agent import Agent
from shadow_heist.env.actions import NUM_ACTIONS, Action
from shadow_heist.env.state_encoder import STATE_SIZE, StateKey, encode
from shadow_heist.env.stealth_env import Observation


class QLearningAgent(Agent):
    name = "q-learning"

    def __init__(
        self,
        alpha: float = 0.1,
        gamma: float = 0.98,
        epsilon: float = 1.0,
        seed: int | None = None,
        encoder: Callable[[Observation], StateKey] = encode,
    ) -> None:
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        # Gözlemi tablo anahtarına çeviren fonksiyon (Sprint 5: kodlamalar karşılaştırılır).
        self.encoder = encoder
        # Ajanın kendi üreteci: ortamın zar atışlarını etkilemez.
        self.rng = np.random.default_rng(seed)
        # Q-tablosu: yalnızca ziyaret edilen durumlar için satır tutulur (seyrek tablo).
        self.q_table: dict[StateKey, np.ndarray] = {}
        # Her durumdan kaç kez öğrenildiği: ısı haritasında durumları ağırlıklandırmak için.
        self.visits: dict[StateKey, int] = {}
        self.last_action_explored = False  # Son seçilen eylem keşif miydi? (arayüz için)

    # ------------------------------------------------------------- değerler
    def q_values(self, state: StateKey) -> np.ndarray:
        """Durumun Q-değerleri. İlk kez görülen durum sıfırlarla başlar."""
        values = self.q_table.get(state)
        if values is None:
            values = np.zeros(NUM_ACTIONS)
            self.q_table[state] = values
        return values

    def state_value(self, state: StateKey) -> float:
        """V(s) = max_a Q(s, a). Isı haritası bu değeri gösterecek."""
        values = self.q_table.get(state)
        return 0.0 if values is None else float(values.max())

    # ---------------------------------------------------------- eylem seçimi
    def act(self, observation: Observation) -> Action:
        """ε-greedy: ε olasılıkla rastgele (keşif), aksi hâlde en iyi eylem (sömürü)."""
        if self.rng.random() < self.epsilon:
            self.last_action_explored = True
            return Action(int(self.rng.integers(NUM_ACTIONS)))
        self.last_action_explored = False
        return self.greedy_action(self.encoder(observation))

    def greedy_action(self, state: StateKey) -> Action:
        values = self.q_values(state)
        # Eşitlikte rastgele seç: hepsi sıfırken hep ilk eylemi (UP) seçmek ajanı kilitlerdi.
        best = np.flatnonzero(values == values.max())
        return Action(int(self.rng.choice(best)))

    @contextmanager
    def evaluation(self) -> Iterator[None]:
        saved, self.epsilon = self.epsilon, 0.0
        try:
            yield
        finally:
            self.epsilon = saved

    # ---------------------------------------------------------------- öğrenme
    def learn(
        self,
        observation: Observation,
        action: Action,
        reward: float,
        next_observation: Observation,
        terminated: bool,
    ) -> float:
        """Tek bir geçişten öğrenir ve TD hatasını döndürür."""
        future = 0.0 if terminated else float(self.q_values(self.encoder(next_observation)).max())
        return self._update(observation, action, reward + self.gamma * future)

    def _update(self, observation: Observation, action: Action, target: float) -> float:
        """Q(s, a) değerini hedefe α kadar yaklaştırır ve TD hatasını döndürür."""
        state = self.encoder(observation)
        self.visits[state] = self.visits.get(state, 0) + 1
        values = self.q_values(state)
        td_error = target - values[action]
        values[action] += self.alpha * td_error
        return td_error

    # ------------------------------------------------------- kaydet / yükle
    def save(self, path: Path | str) -> None:
        """Q-tablosunu `.npz` olarak kaydeder (pickle değil: dosya açılırken kod çalışmaz)."""
        states = np.array(list(self.q_table), dtype=np.int16).reshape(len(self.q_table), STATE_SIZE)
        values = np.array(list(self.q_table.values())).reshape(len(self.q_table), NUM_ACTIONS)
        visits = np.array([self.visits.get(s, 0) for s in self.q_table], dtype=np.int64)
        np.savez_compressed(
            path, states=states, values=values, visits=visits, alpha=self.alpha, gamma=self.gamma
        )

    @classmethod
    def load(cls, path: Path | str, seed: int | None = None) -> "QLearningAgent":
        with np.load(path, allow_pickle=False) as data:
            agent = cls(
                alpha=float(data["alpha"]), gamma=float(data["gamma"]), epsilon=0.0, seed=seed
            )
            visits = data["visits"] if "visits" in data else np.zeros(len(data["states"]))
            for state, values, count in zip(data["states"], data["values"], visits, strict=True):
                key = tuple(int(x) for x in state)
                agent.q_table[key] = values.astype(float)
                if count:
                    agent.visits[key] = int(count)
        return agent
