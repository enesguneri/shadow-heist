"""Tüm ajanların ortak arayüzü."""

from abc import ABC, abstractmethod

from shadow_heist.env.actions import Action
from shadow_heist.env.stealth_env import Observation


class Agent(ABC):
    """Bir gözlem alıp bir eylem döndüren her şey bir ajandır.

    Öğrenen ajanlar (Sprint 3) bu arayüze öğrenme metotları ekleyecek; eğitim ve
    değerlendirme kodu ise yalnızca `act` metoduna bağımlı kalacak.
    """

    name: str = "agent"

    @abstractmethod
    def act(self, observation: Observation) -> Action:
        """Verilen durumda yapılacak eylemi seçer."""
