"""Tüm ajanların ortak arayüzü."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager

from shadow_heist.env.actions import Action
from shadow_heist.env.stealth_env import Observation


class Agent(ABC):
    """Bir gözlem alıp bir eylem döndüren her şey bir ajandır.

    Öğrenen ajanlar bu arayüze öğrenme metotları ekler; değerlendirme kodu ise yalnızca
    `act` metoduna ve `evaluation` bağlamına bağımlı kalır.
    """

    name: str = "agent"

    @abstractmethod
    def act(self, observation: Observation) -> Action:
        """Verilen durumda yapılacak eylemi seçer."""

    @contextmanager
    def evaluation(self) -> Iterator[None]:
        """Değerlendirme süresince keşfi kapatır. Öğrenmeyen ajanlarda bir şey yapmaz."""
        yield
