"""DQN ajanı: Q-Learning'in tablo yerine sinir ağı kullanan hali (Mnih et al., 2015).

Güncelleme fikri Q-Learning ile aynıdır: Q(s, a), `r + γ · max Q(s', ·)` hedefine yaklaştırılır.
Tabloda yalnızca o satır değişirdi; ağda ise benzer durumların tahmini de değişir. Ajan bu sayede
hiç görmediği durumda da karar verebilir. Bedeli kararsızlıktır; üç yöntem onu azaltır:

- **Tekrar belleği:** öğrenme son adımdan değil, geçmişten rastgele seçilen 64 deneyimden yapılır.
- **Hedef ağ:** hedef, ağın arada bir yenilenen eski bir kopyasıyla hesaplanır; sürekli kaymaz.
- **Double DQN** (van Hasselt et al., 2016): en iyi eylemi güncel ağ seçer, değerini hedef ağ
  söyler; `max` işleminin aşırı iyimserliği azalır.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from shadow_heist.agents.base_agent import Agent
from shadow_heist.agents.network import MLP, Adam
from shadow_heist.config import DQNConfig
from shadow_heist.env.actions import NUM_ACTIONS, Action
from shadow_heist.env.map_knowledge import FEATURE_SIZE, MapKnowledge
from shadow_heist.env.stealth_env import Observation


class ReplayBuffer:
    """Son `size` deneyim; dolunca en eskinin üzerine yazılır."""

    def __init__(self, size: int) -> None:
        self.size = size
        self.added = 0
        self.states = np.zeros((size, FEATURE_SIZE), dtype=np.float32)
        self.next_states = np.zeros((size, FEATURE_SIZE), dtype=np.float32)
        self.actions = np.zeros(size, dtype=np.int64)
        self.rewards = np.zeros(size, dtype=np.float32)
        self.terminated = np.zeros(size, dtype=np.float32)

    def __len__(self) -> int:
        return min(self.added, self.size)

    def add(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        terminated: bool,
    ) -> None:
        i = self.added % self.size
        self.states[i] = state
        self.actions[i] = action
        self.rewards[i] = reward
        self.next_states[i] = next_state
        self.terminated[i] = terminated
        self.added += 1


class DQNAgent(Agent):
    name = "dqn"

    def __init__(self, config: DQNConfig | None = None) -> None:
        self.config = config or DQNConfig()
        self.rng = np.random.default_rng(self.config.seed)
        self.network = MLP((FEATURE_SIZE, *self.config.hidden, NUM_ACTIONS), self.rng)
        self.epsilon = 0.0
        self.knowledge: MapKnowledge | None = None
        self._training: tuple[ReplayBuffer, Adam] | None = None  # ilk `learn` çağrısında kurulur
        self._target = self.network.copy_parameters()

    # ---------------------------------------------------------- oynama
    def enter(self, knowledge: MapKnowledge) -> None:
        """Ajanı bir haritaya sokar; `act` bu haritanın planını kullanır."""
        self.knowledge = knowledge

    def q_values(self, observation: Observation) -> np.ndarray:
        if self.knowledge is None:
            raise RuntimeError("Önce enter() ile bir haritaya girilmeli")
        return self.network.predict(self.knowledge.features(observation))

    def act(self, observation: Observation) -> Action:
        if self._explores():
            return Action(int(self.rng.integers(NUM_ACTIONS)))
        return Action(int(self.q_values(observation).argmax()))

    def choose(self, state: np.ndarray) -> int:
        """`act`in eğitimdeki hali: girdi zaten hesaplanmışsa yeniden hesaplamaz."""
        if self._explores():
            return int(self.rng.integers(NUM_ACTIONS))
        return int(self.network.predict(state).argmax())

    def _explores(self) -> bool:
        return self.epsilon > 0 and self.rng.random() < self.epsilon

    @contextmanager
    def evaluation(self) -> Iterator[None]:
        saved, self.epsilon = self.epsilon, 0.0
        try:
            yield
        finally:
            self.epsilon = saved

    # ---------------------------------------------------------- öğrenme
    def learn(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        terminated: bool,
    ) -> None:
        """Deneyimi belleğe ekler; sırası geldiyse bellekten bir yığınla ağı günceller."""
        config = self.config
        if self._training is None:
            self._training = (ReplayBuffer(config.buffer_size), Adam(self.network.parameters))
        buffer, optimizer = self._training
        buffer.add(state, action, reward / config.reward_scale, next_state, terminated)
        if buffer.added < config.warmup or buffer.added % config.train_every:
            return
        batch = self.rng.integers(len(buffer), size=config.batch_size)
        self._update(buffer, optimizer, batch)
        if optimizer.updates % config.target_every == 0:
            self._target = self.network.copy_parameters()

    def _update(self, buffer: ReplayBuffer, optimizer: Adam, batch: np.ndarray) -> None:
        config = self.config
        rows = np.arange(len(batch))
        next_states = buffer.next_states[batch]
        best = self.network.predict(next_states).argmax(axis=1)
        future = self.network.predict(next_states, self._target)[rows, best]
        # Zaman aşımında terminated=False: oyun aslında bitmediği için gelecek değer korunur.
        targets = buffer.rewards[batch] + config.gamma * (1 - buffer.terminated[batch]) * future

        actions = buffer.actions[batch]
        activations = self.network.forward(buffer.states[batch])
        errors = activations[-1][rows, actions] - targets
        # Yalnızca yapılan eylemin çıktısı düzeltilir. Huber: büyük hatalar ±1'e kırpılır.
        gradient = np.zeros_like(activations[-1])
        gradient[rows, actions] = np.clip(errors, -1.0, 1.0) / len(batch)
        progress = min(buffer.added / config.steps, 1.0)
        rate = config.learning_rate + progress * (config.final_learning_rate - config.learning_rate)
        optimizer.step(self.network.parameters, self.network.gradients(activations, gradient), rate)

    # ---------------------------------------------------------- kaydet / yükle
    def save(self, path: Path | str) -> None:
        arrays = {f"p{i}": p for i, p in enumerate(self.network.parameters)}
        np.savez_compressed(path, hidden=np.array(self.config.hidden), **arrays)

    @classmethod
    def load(cls, path: Path | str) -> "DQNAgent":
        with np.load(path, allow_pickle=False) as data:
            agent = cls(DQNConfig(hidden=tuple(int(h) for h in data["hidden"])))
            agent.network.parameters = [data[f"p{i}"] for i in range(len(agent.network.parameters))]
        return agent
