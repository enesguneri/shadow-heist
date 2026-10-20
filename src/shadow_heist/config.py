"""Ortam ve ödül yapılandırması.

Ayarlanabilir tüm sayılar tek bir yerde durur. Böylece deneylerde (Sprint 5) bir değeri
değiştirmek için kodun içinde arama yapmak gerekmez.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RewardConfig:
    """Ödül fonksiyonunun katsayıları.

    Değerler toplanır: duvara çarpan bir adım `step + wall_bump` ödülü alır.
    """

    step: float = -1.0  # Her adımın bedeli: ajanı oyalanmaktan caydırır.
    wall_bump: float = -3.0  # Duvara çarpmanın ek cezası: anlamsız eylemleri caydırır.
    item_pickup: float = 50.0  # Ara hedef: hazineyi almak.
    escape: float = 200.0  # Asıl hedef: hazineyle çıkışa ulaşmak (bölüm biter).


@dataclass(frozen=True)
class EnvConfig:
    """Ortamın kuralları."""

    max_steps: int = 300  # Bu sınıra ulaşan bölüm "zaman aşımı" (truncation) ile kesilir.
    slip_prob: float = 0.05  # Hareketin istenen yöne dik bir yöne kayma olasılığı.
    rewards: RewardConfig = field(default_factory=RewardConfig)

    def __post_init__(self) -> None:
        if self.max_steps <= 0:
            raise ValueError(f"max_steps pozitif olmalı, verilen: {self.max_steps}")
        if not 0.0 <= self.slip_prob <= 1.0:
            raise ValueError(f"slip_prob [0, 1] aralığında olmalı, verilen: {self.slip_prob}")
