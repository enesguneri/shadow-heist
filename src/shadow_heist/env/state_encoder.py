"""Ham gözlemi Q-tablosunun anahtarı olan küçük, ayrık bir demete (tuple) dönüştürür.

Tablo tabanlı Q-Learning her farklı durum için ayrı bir satır tutar. Gardiyanın tam konumunu
saklamak durum sayısını çok büyütür, bu yüzden gardiyanın hırsıza göre konumu her eksende
beş aralığa (kova) indirgenir:

    fark   ≤ -3   -2..-1    0    1..2   ≥ 3
    kova    -2      -1      0     1      2

Böylece "gardiyan iki hücre sağımda" ile "gardiyan bir hücre sağımda" aynı kovaya düşer ve
ajan bu iki durumda öğrendiğini paylaşır (genelleme). Bedeli bilgi kaybıdır.
"""

from shadow_heist.env.guard import GuardMode
from shadow_heist.env.stealth_env import Observation

StateKey = tuple[int, ...]
STATE_SIZE = 7  # Durum demetinin uzunluğu (boş tablo kaydedilirken dizi şekli için gerekli).

NEAR_RANGE = 2  # Bu mesafeye kadar "yakın", ötesi "uzak".
NO_GUARD = (0, 0, -1, 0)  # Haritada gardiyan yoksa kullanılan sabit gardiyan kısmı.


def bucket(delta: int) -> int:
    """Bir eksendeki farkı {-2, -1, 0, 1, 2} kovalarından birine indirger."""
    if delta == 0:
        return 0
    sign = 1 if delta > 0 else -1
    return sign if abs(delta) <= NEAR_RANGE else 2 * sign


def encode(observation: Observation) -> StateKey:
    """(satır, sütun, hazine, gardiyan_dsatır, gardiyan_dsütun, gardiyan_yön, araştırıyor_mu)"""
    thief = observation.thief
    base = (thief.row, thief.col, int(observation.has_item))
    guard = observation.guard
    if guard is None:
        return base + NO_GUARD
    return base + (
        bucket(guard.position.row - thief.row),
        bucket(guard.position.col - thief.col),
        int(guard.facing),
        int(guard.mode is GuardMode.INVESTIGATE),
    )


def encode_exact(observation: Observation) -> StateKey:
    """Kovasız kodlama: gardiyanın konumu göreli değil, tam hücre (Sprint 5 karşılaştırması).

    (satır, sütun, hazine, gardiyan_satır, gardiyan_sütun, gardiyan_yön, araştırıyor_mu)
    """
    thief = observation.thief
    base = (thief.row, thief.col, int(observation.has_item))
    guard = observation.guard
    if guard is None:
        return base + NO_GUARD
    return base + (
        guard.position.row,
        guard.position.col,
        int(guard.facing),
        int(guard.mode is GuardMode.INVESTIGATE),
    )
