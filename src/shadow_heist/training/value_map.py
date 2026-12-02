"""Q-tablosundan hücre başına değer haritası (ısı haritasının verisi).

Bir hücreye düşen pek çok durum vardır (gardiyanın her konumu ve yönü için ayrı bir durum).
Hücrenin değeri, bu durumların V(s) = max_a Q(s, a) değerlerinin ziyaret sayısına göre
ağırlıklı ortalamasıdır. Sık yaşanan durumlar haritayı daha çok belirler.

İki ayrı harita vardır, çünkü hazineyi almadan önce ve sonra ajanın hedefi farklıdır:
    has_item=False → değer hazineye doğru artar
    has_item=True  → değer çıkışa doğru artar
"""

import numpy as np

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.env.actions import NUM_ACTIONS
from shadow_heist.env.grid_map import GridMap


def value_map(agent: QLearningAgent, grid_map: GridMap, has_item: bool) -> np.ndarray:
    """(yükseklik × genişlik) dizi. Hiç görülmemiş hücreler ve duvarlar NaN."""
    weighted = np.zeros((grid_map.height, grid_map.width))
    weights = np.zeros_like(weighted)
    for state, values in agent.q_table.items():
        row, col, item = state[0], state[1], state[2]
        if item != int(has_item):
            continue
        # Hiç öğrenilmemiş (yalnızca seçim sırasında açılmış) durumlar haritayı etkilemez.
        count = agent.visits.get(state, 0)
        if count == 0:
            continue
        weighted[row, col] += count * values.max()
        weights[row, col] += count
    with np.errstate(invalid="ignore", divide="ignore"):
        result = weighted / weights
    result[weights == 0] = np.nan
    return result


def _learned_states(agent: QLearningAgent, has_item: bool):
    """Bu fazdaki, en az bir kez güncellenmiş durumlar: (satır, sütun, ziyaret, Q-değerleri)."""
    for state, values in agent.q_table.items():
        count = agent.visits.get(state, 0)
        if state[2] == int(has_item) and count > 0:
            yield state[0], state[1], count, values


def policy_map(agent: QLearningAgent, grid_map: GridMap, has_item: bool) -> np.ndarray:
    """Hücre başına politika: ziyaret ağırlıklı ortalama Q-vektörünün en büyük olduğu eylem.

    Sonuç tamsayı dizisidir (eylem indisi); bilinmeyen hücreler ve duvarlar -1.
    Ok, o hücrede "çoğu durumda" ajanın ne yapmayı öğrendiğini gösterir; tek bir durumun
    kararı değildir (gardiyanın konumuna göre gerçek karar farklı olabilir).
    """
    weighted = np.zeros((grid_map.height, grid_map.width, NUM_ACTIONS))
    weights = np.zeros((grid_map.height, grid_map.width))
    for row, col, count, values in _learned_states(agent, has_item):
        weighted[row, col] += count * values
        weights[row, col] += count
    result = weighted.argmax(axis=2)
    result[weights == 0] = -1
    return result


def cell_counts(
    agent: QLearningAgent, grid_map: GridMap, has_item: bool
) -> tuple[np.ndarray, np.ndarray]:
    """Hücre başına (toplam ziyaret sayısı, öğrenilmiş durum sayısı). Isı haritası ipucu için."""
    visits = np.zeros((grid_map.height, grid_map.width), dtype=np.int64)
    states = np.zeros_like(visits)
    for row, col, count, _ in _learned_states(agent, has_item):
        visits[row, col] += count
        states[row, col] += 1
    return visits, states
