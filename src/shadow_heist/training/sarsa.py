"""SARSA'nın eğitim bölümü.

`trainer.run_training_episode`'dan ayrı durmasının nedeni sıradır: SARSA sonraki eylemi
güncellemeden ÖNCE seçmek zorundadır, Q-Learning döngüsü ise sonra seçer. Q-Learning döngüsü
değiştirilseydi eski eğitimler ve yeniden simülasyon (replay) birebir aynı çıkmazdı.
"""

from shadow_heist.agents.sarsa_agent import SarsaAgent
from shadow_heist.config import TrainConfig
from shadow_heist.env.stealth_env import StealthEnv
from shadow_heist.training.trainer import EpisodeRecord, epsilon_at


def run_sarsa_episode(
    env: StealthEnv, agent: SarsaAgent, episode: int, config: TrainConfig
) -> EpisodeRecord:
    """Tek bir SARSA bölümü: (s, a, r, s', a') beşlisinden öğrenir ve a'yü gerçekten uygular."""
    agent.epsilon = epsilon_at(episode, config)
    observation, _ = env.reset()
    action = agent.act(observation)
    total_reward = 0.0
    while True:
        result = env.step(action)
        total_reward += result.reward
        # Zaman aşımında oyun aslında bitmediği için sonraki eylem yine seçilir (bootstrap).
        next_action = None if result.terminated else agent.act(result.observation)
        agent.learn(
            observation, action, result.reward, result.observation, result.terminated, next_action
        )
        if result.terminated or result.truncated:
            return EpisodeRecord(
                episode=episode,
                total_reward=total_reward,
                steps=result.info["step"],
                outcome=result.info["outcome"],
                picked_item=result.observation.has_item,
                epsilon=agent.epsilon,
            )
        observation, action = result.observation, next_action
