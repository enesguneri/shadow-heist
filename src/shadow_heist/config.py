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
    spotted: float = -20.0  # Gardiyan gördü, şüphe arttı: riskli davranışa erken sinyal.
    caught: float = -200.0  # Alarm ya da yakalanma (bölüm biter).


@dataclass(frozen=True)
class GuardConfig:
    """Reaktif gardiyanın algı ve davranış parametreleri."""

    # --- Görme ---
    vision_range: float = 4.0  # Görüş menzili (hücre, Öklid mesafesi).
    fov_degrees: float = 90.0  # Görüş konisinin toplam açısı.
    detect_prob_near: float = 1.0  # Bitişik hücrede görülme olasılığı.
    detect_prob_far: float = 0.4  # Menzil sınırında görülme olasılığı (arası doğrusal).
    shadow_factor: float = 0.3  # Gölgedeki hırsızın görülme olasılığı çarpanı.
    # --- Duyma ---
    hearing_radius: int = 2  # Hareket sesinin duyulabildiği Manhattan mesafesi.
    hearing_prob: float = 0.5  # Menzil içindeki bir sesin duyulma olasılığı.
    # --- Şüphe metresi ---
    alarm_threshold: int = 2  # Şüphe bu değere ulaşınca alarm (bölüm biter).
    suspicion_decay_steps: int = 10  # Bu kadar adım görmezse şüphe 1 azalır.
    # --- Devriye ve araştırma ---
    pause_prob: float = 0.10  # Devriyede durup etrafa bakma olasılığı.
    wander_prob: float = 0.05  # Devriyede rastgele bir komşuya sapma olasılığı.
    investigate_linger: int = 3  # Araştırdığı noktada etrafa bakarak bekleyeceği adım.

    def __post_init__(self) -> None:
        probabilities = {
            "detect_prob_near": self.detect_prob_near,
            "detect_prob_far": self.detect_prob_far,
            "shadow_factor": self.shadow_factor,
            "hearing_prob": self.hearing_prob,
            "pause_prob": self.pause_prob,
            "wander_prob": self.wander_prob,
        }
        for name, value in probabilities.items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} [0, 1] aralığında olmalı, verilen: {value}")
        if self.pause_prob + self.wander_prob > 1.0:
            raise ValueError("pause_prob + wander_prob en fazla 1 olabilir")
        if not 0.0 < self.fov_degrees <= 360.0:
            raise ValueError(f"fov_degrees (0, 360] aralığında olmalı: {self.fov_degrees}")
        if self.vision_range <= 0 or self.alarm_threshold < 1:
            raise ValueError("vision_range pozitif, alarm_threshold en az 1 olmalı")


@dataclass(frozen=True)
class EnvConfig:
    """Ortamın kuralları."""

    max_steps: int = 300  # Bu sınıra ulaşan bölüm "zaman aşımı" (truncation) ile kesilir.
    slip_prob: float = 0.05  # Hareketin istenen yöne dik bir yöne kayma olasılığı.
    guard_enabled: bool = True  # Kapatılırsa haritadaki 'G' yok sayılır (deney/test için).
    rewards: RewardConfig = field(default_factory=RewardConfig)
    guard: GuardConfig = field(default_factory=GuardConfig)

    def __post_init__(self) -> None:
        if self.max_steps <= 0:
            raise ValueError(f"max_steps pozitif olmalı, verilen: {self.max_steps}")
        if not 0.0 <= self.slip_prob <= 1.0:
            raise ValueError(f"slip_prob [0, 1] aralığında olmalı, verilen: {self.slip_prob}")


@dataclass(frozen=True)
class TrainConfig:
    """Q-Learning eğitiminin hiperparametreleri."""

    episodes: int = 20_000
    alpha: float = 0.1  # Öğrenme oranı: tahmin, her güncellemede hedefe ne kadar yaklaşır.
    gamma: float = 0.98  # İndirim faktörü: uzaktaki ödüllerin bugünkü ağırlığı.
    epsilon_start: float = 1.0  # Başta tamamen keşif.
    epsilon_end: float = 0.05  # Sonda ara sıra keşif.
    epsilon_decay_fraction: float = 0.8  # ε, eğitimin bu oranı boyunca üstel olarak azalır.
    seed: int = 0

    def __post_init__(self) -> None:
        if self.episodes <= 0:
            raise ValueError(f"episodes pozitif olmalı, verilen: {self.episodes}")
        if not 0.0 < self.alpha <= 1.0:
            raise ValueError(f"alpha (0, 1] aralığında olmalı, verilen: {self.alpha}")
        if not 0.0 <= self.gamma <= 1.0:
            raise ValueError(f"gamma [0, 1] aralığında olmalı, verilen: {self.gamma}")
        if not 0.0 < self.epsilon_end <= self.epsilon_start <= 1.0:
            raise ValueError("0 < epsilon_end <= epsilon_start <= 1 olmalı")
        if not 0.0 < self.epsilon_decay_fraction <= 1.0:
            raise ValueError("epsilon_decay_fraction (0, 1] aralığında olmalı")


@dataclass(frozen=True)
class DQNConfig:
    """DQN eğitiminin hiperparametreleri. Süre bölümle değil, ortam adımıyla ölçülür."""

    steps: int = 1_000_000
    hidden: tuple[int, ...] = (128, 128)  # Gizli katmanların nöron sayıları.
    gamma: float = 0.98
    learning_rate: float = 5e-4
    final_learning_rate: float = 5e-5  # Eğitim boyunca doğrusal olarak buna iner.
    epsilon_start: float = 1.0
    epsilon_end: float = 0.05
    epsilon_decay_fraction: float = 0.4  # ε, adımların bu oranı boyunca doğrusal azalır.
    buffer_size: int = 100_000  # Tekrar belleği: en son bu kadar deneyim saklanır.
    batch_size: int = 64
    warmup: int = 2_000  # Öğrenme, bellekte bu kadar deneyim birikince başlar.
    train_every: int = 3  # Her bu kadar adımda bir güncelleme.
    target_every: int = 1_000  # Hedef ağ, bu kadar güncellemede bir yenilenir.
    reward_scale: float = 50.0  # Ödüller buna bölünür: ağın çıktıları küçük kalsın.
    seed: int = 0

    def __post_init__(self) -> None:
        if min(self.steps, self.batch_size, self.train_every, self.target_every) <= 0:
            raise ValueError("steps, batch_size, train_every ve target_every pozitif olmalı")
        if not self.batch_size <= self.warmup <= self.buffer_size:
            raise ValueError("batch_size <= warmup <= buffer_size olmalı")
        if not 0.0 < self.epsilon_decay_fraction <= 1.0:
            raise ValueError("epsilon_decay_fraction (0, 1] aralığında olmalı")
