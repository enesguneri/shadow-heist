"""Tablo tabanlı SARSA ajanı (Rummery & Niranjan, 1994).

Q-Learning'den tek farkı güncelleme hedefidir:

    Q-Learning:  r + γ · max_a' Q(s', a')   bundan sonra EN İYİ eylem yapılacakmış gibi
    SARSA:       r + γ · Q(s', a')          bundan sonra GERÇEKTEN yapılacak eylemle

a', ε-greedy ile seçilmiş sonraki eylemdir; keşif hamlesi de olabilir. Bu yüzden SARSA, ara sıra
hata yapan kendi davranışının değerini öğrenir (on-policy).
"""

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.env.actions import Action
from shadow_heist.env.stealth_env import Observation


class SarsaAgent(QLearningAgent):
    name = "sarsa"

    def learn(
        self,
        observation: Observation,
        action: Action,
        reward: float,
        next_observation: Observation,
        terminated: bool,
        next_action: Action | None = None,
    ) -> float:
        """`next_action`: s' durumunda seçilmiş eylem. Bölüm gerçekten bittiyse gerekmez."""
        if terminated:
            return self._update(observation, action, reward)
        if next_action is None:
            raise ValueError("SARSA güncellemesi sonraki eylemi (next_action) gerektirir")
        future = float(self.q_values(self.encoder(next_observation))[next_action])
        return self._update(observation, action, reward + self.gamma * future)
