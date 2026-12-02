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


@dataclass(frozen=True)
class RunInfo:
    level: str
    guard_enabled: bool
    train: TrainConfig
    checkpoint_every: int

    @property
    def env_config(self) -> EnvConfig:
        return EnvConfig(guard_enabled=self.guard_enabled)


class RunFiles:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    @classmethod
    def for_run(cls, level: str, seed: int, guard_enabled: bool) -> "RunFiles":
        suffix = "" if guard_enabled else "_noguard"
        return cls(MODELS_DIR / f"{level}{suffix}_seed{seed}")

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
        self.info_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def load_info(self) -> RunInfo:
        data = json.loads(self.info_path.read_text(encoding="utf-8"))
        return RunInfo(
            level=data["level"],
            guard_enabled=data["guard_enabled"],
            train=TrainConfig(**data["train"]),
            checkpoint_every=data["checkpoint_every"],
        )

    def save_evaluation(self, reports: list[EvaluationReport], seed: int) -> None:
        """Değerlendirme sonuçlarını kaydeder; arayüz ajanın başarı oranını buradan okur."""
        data = {"seed": seed, "reports": [asdict(r) for r in reports]}
        self.evaluation_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def load_evaluation(self) -> tuple[list[EvaluationReport], int]:
        data = json.loads(self.evaluation_path.read_text(encoding="utf-8"))
        return [EvaluationReport(**r) for r in data["reports"]], data["seed"]
