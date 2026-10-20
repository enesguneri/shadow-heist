"""Rastgele ajan: karşılaştırmalar için alt sınır (baseline)."""

import numpy as np

from shadow_heist.agents.base_agent import Agent
from shadow_heist.env.actions import NUM_ACTIONS, Action
from shadow_heist.env.stealth_env import Observation


class RandomAgent(Agent):
    """Durumu tamamen yok sayar ve her adımda eşit olasılıkla bir eylem seçer.

    "Hiç öğrenme olmasaydı ne olurdu?" sorusunun cevabıdır.
    """

    name = "random"

    def __init__(self, seed: int | None = None) -> None:
        # Ajanın kendi üreteci vardır; ortamın zar atışlarını etkilemez.
        self.rng = np.random.default_rng(seed)

    def act(self, observation: Observation) -> Action:
        return Action(int(self.rng.integers(NUM_ACTIONS)))
