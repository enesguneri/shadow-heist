"""Ödül fonksiyonu (R).

Ortam bir adımda "ne olduğunu" (olayları) belirler; bu modül olayları sayıya çevirir.
Ödül mantığını tek yerde tutmak, ödül ayarlama ve ablasyon deneylerini kolaylaştırır.
"""

from dataclasses import dataclass

from shadow_heist.config import RewardConfig


@dataclass(frozen=True)
class StepEvents:
    """Bir adımda gerçekleşen, ödülü etkileyen olaylar."""

    bumped_wall: bool = False
    picked_item: bool = False
    escaped: bool = False


def compute_reward(events: StepEvents, config: RewardConfig) -> float:
    reward = config.step
    if events.bumped_wall:
        reward += config.wall_bump
    if events.picked_item:
        reward += config.item_pickup
    if events.escaped:
        reward += config.escape
    return reward
