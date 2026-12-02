"""Eğitimdeki herhangi bir bölümü kontrol noktasından yeniden üretir.

Adımlar:
    1. Bölüm N'den önceki en yakın kontrol noktası yüklenir (ör. N = 1234 → bölüm 1000).
    2. Aradaki bölümler (1000..1233) kayıt yapılmadan, eğitimdeki gibi öğrenerek yeniden oynatılır.
    3. Bölüm N adım adım kaydedilir.

Ortam ve ajan, eğitimle aynı fonksiyondan (`make_run`) ve aynı tohumlarla kurulduğu için
yeniden üretilen bölüm orijinalinin birebir aynısıdır.
"""

from collections.abc import Callable

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.grid_map import GridMap
from shadow_heist.training.checkpoints import CheckpointStore, restore
from shadow_heist.training.recorder import RecordedEpisode, record_episode
from shadow_heist.training.trainer import make_run, run_training_episode


def replay_episode(
    grid_map: GridMap,
    env_config: EnvConfig,
    config: TrainConfig,
    store: CheckpointStore,
    episode: int,
    before_record: Callable[[QLearningAgent], None] | None = None,
) -> RecordedEpisode:
    """Bölüm N'i yeniden üretir.

    `before_record`, bölüm N başlamadan hemen önceki ajanla çağrılır (ör. o anki ısı haritası için).
    """
    if not 0 <= episode < config.episodes:
        raise ValueError(f"Bölüm {episode} eğitim aralığının (0..{config.episodes - 1}) dışında")
    env, agent = make_run(grid_map, env_config, config)
    checkpoint = store.latest_at_or_before(episode)
    restore(checkpoint, agent, env)
    for k in range(checkpoint.episode, episode):
        run_training_episode(env, agent, k, config)
    if before_record is not None:
        before_record(agent)
    return record_episode(env, agent, episode, config)
