"""Bir eğitim çalışmasının klasör düzeni.

    models/<çalışma>/
        run.json        seviye, gardiyan açık mı, eğitim hiperparametreleri
        q_final.npz     eğitim sonundaki Q-tablosu
        history.csv     her bölümün özeti
        evaluation.json eğitim sonundaki değerlendirme (Q-learning + karşılaştırma ajanları)
        checkpoints/    ep_0000000.npz, ep_0000250.npz, ...

Yeniden simülasyon için gereken her şey bu klasörde durur.
"""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.grid_map import MAPS_DIR
from shadow_heist.training.evaluator import EvaluationReport

MODELS_DIR = MAPS_DIR.parent / "models"
DQN_WEIGHTS = "dqn.npz"  # Her haritada oynayan DQN ajanı (Sprint 6); bir eğitime ait değildir.
DQN_INFO = "dqn.json"


@dataclass(frozen=True)
class RunInfo:
    level: str
    guard_enabled: bool
    train: TrainConfig
    checkpoint_every: int
    # Eğitim erken durdurulduysa tamamlanan bölüm sayısı (karar 2.3); bittiyse None.
    stopped_at: int | None = None

    @property
    def env_config(self) -> EnvConfig:
        return EnvConfig(guard_enabled=self.guard_enabled)

    @property
    def episodes_done(self) -> int:
        """Kaydedilmiş bölüm sayısı: durdurulmuş eğitimde yalnızca bu kadarı izlenebilir."""
        return self.train.episodes if self.stopped_at is None else self.stopped_at


def run_id_for(level: str, seed: int, guard_enabled: bool) -> str:
    """Eğitim klasörünün adı: `level_02_seed0`, gardiyansızsa `level_02_noguard_seed0`."""
    suffix = "" if guard_enabled else "_noguard"
    return f"{level}{suffix}_seed{seed}"


class RunFiles:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    @classmethod
    def for_run(cls, level: str, seed: int, guard_enabled: bool) -> "RunFiles":
        return cls(MODELS_DIR / run_id_for(level, seed, guard_enabled))

    @property
    def info_path(self) -> Path:
        return self.directory / "run.json"

    @property
    def model_path(self) -> Path:
        return self.directory / "q_final.npz"

    @property
    def history_path(self) -> Path:
        return self.directory / "history.csv"

    @property
    def evaluation_path(self) -> Path:
        return self.directory / "evaluation.json"

    @property
    def checkpoint_dir(self) -> Path:
        return self.directory / "checkpoints"

    def save_info(self, info: RunInfo) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        data = {
            "level": info.level,
            "guard_enabled": info.guard_enabled,
            "checkpoint_every": info.checkpoint_every,
            "train": asdict(info.train),
        }
        if info.stopped_at is not None:
            data["stopped_at"] = info.stopped_at
        self.info_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def load_info(self) -> RunInfo:
        data = json.loads(self.info_path.read_text(encoding="utf-8"))
        return RunInfo(
            level=data["level"],
            guard_enabled=data["guard_enabled"],
            train=TrainConfig(**data["train"]),
            checkpoint_every=data["checkpoint_every"],
            stopped_at=data.get("stopped_at"),
        )

    def save_evaluation(self, reports: list[EvaluationReport], seed: int) -> None:
        """Değerlendirme sonuçlarını kaydeder; arayüz ajanın başarı oranını buradan okur."""
        data = {"seed": seed, "reports": [asdict(r) for r in reports]}
        self.evaluation_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def load_evaluation(self) -> tuple[list[EvaluationReport], int]:
        data = json.loads(self.evaluation_path.read_text(encoding="utf-8"))
        return [EvaluationReport(**r) for r in data["reports"]], data["seed"]
