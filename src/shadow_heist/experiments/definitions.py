"""Deney tanımları: hangi eğitimler, hangi ayarlarla yapılacak.

Bir deney, adlandırılmış varyantlardan oluşur; her varyant SEEDS'teki her tohumla bir kez eğitilir.
Aynı ayarlı eğitim birden çok deneyde geçebilir (ör. varsayılan ayar); yalnızca bir kez koşulur.
"""

from dataclasses import dataclass, replace

from shadow_heist.config import TrainConfig
from shadow_heist.experiments.scale_maps import MAP_NUMBERS, SIZES, level_name

SEEDS = (0, 1, 2, 3, 4)
EPISODES = {"level_01": 20_000, "level_02": 50_000}


@dataclass(frozen=True)
class RunSpec:
    """Tek bir eğitimi tam olarak belirleyen ayarlar."""

    level: str
    config: TrainConfig
    algorithm: str = "q-learning"  # "q-learning" | "sarsa"
    encoding: str = "bucketed"  # "bucketed" | "exact"
    guard_enabled: bool = True

    @property
    def key(self) -> str:
        """Ham kayıt dosyasının adı: aynı ayarlar → aynı ad."""
        c = self.config
        level = self.level.replace("/", "_")  # "scale/scale_08_0" klasör ayracı içerir
        guard = "" if self.guard_enabled else "-noguard"
        return (
            f"{level}{guard}-{self.algorithm}-{self.encoding}-ep{c.episodes}-a{c.alpha:g}"
            f"-g{c.gamma:g}-d{c.epsilon_decay_fraction:g}-s{c.seed}"
        )


@dataclass(frozen=True)
class Variant:
    """Karşılaştırılan seçeneklerden biri. `group`: grafikte aynı panele düşenler.

    `levels` verilirse her seed ayrı bir haritada koşar (ölçeklenme deneyi): `levels[seed]`.
    """

    group: str
    label: str
    spec: RunSpec
    levels: tuple[str, ...] = ()

    def runs(self, seeds: tuple[int, ...]) -> list[RunSpec]:
        config = self.spec.config
        return [
            replace(
                self.spec,
                level=self.levels[s] if self.levels else self.spec.level,
                config=replace(config, seed=s),
            )
            for s in seeds
        ]


@dataclass(frozen=True)
class Experiment:
    name: str
    variants: tuple[Variant, ...]


def _spec(
    level: str, algorithm: str = "q-learning", encoding: str = "bucketed", **train
) -> RunSpec:
    train.setdefault("episodes", EPISODES.get(level))
    return RunSpec(level, TrainConfig(**train), algorithm, encoding)


def _algorithms() -> Experiment:
    return Experiment(
        "algorithms",
        tuple(
            Variant(level, algorithm, _spec(level, algorithm))
            for level in EPISODES
            for algorithm in ("q-learning", "sarsa")
        ),
    )


def _hyperparameters() -> Experiment:
    """Her seferinde tek bir ayar değişir; diğerleri TrainConfig'in varsayılanında kalır."""
    grid = {
        "alpha": (0.05, 0.1, 0.3),
        "gamma": (0.9, 0.95, 0.98, 0.99),
        "epsilon_decay_fraction": (0.5, 0.8, 1.0),
    }
    return Experiment(
        "hyperparameters",
        tuple(
            Variant(name, f"{value:g}", _spec("level_01", **{name: value}))
            for name, values in grid.items()
            for value in values
        ),
    )


def _encoding() -> Experiment:
    return Experiment(
        "encoding",
        tuple(
            Variant(level, encoding, _spec(level, encoding=encoding))
            for level in EPISODES
            for encoding in ("bucketed", "exact")
        ),
    )


def _scaling() -> Experiment:
    """Harita boyutu; gardiyansız (boyutun saf etkisi) ve gardiyanlı (gerçek oyun).

    Bir koşuldaki tüm boyutlar aynı bölüm sayısını alır: ε takvimi bölüm sayısına bağlıdır ve
    farklı bütçeler "gereken bölüm sayısı" ölçümünü kendiliğinden değiştirirdi (5b bulgusu).
    """
    budget = {False: 5_000, True: 50_000}
    variants = []
    for guard, episodes in budget.items():
        for size in SIZES:
            levels = tuple(level_name(size, k) for k in MAP_NUMBERS)
            spec = RunSpec(levels[0], TrainConfig(episodes=episodes), guard_enabled=guard)
            group = "guard" if guard else "no_guard"
            variants.append(Variant(group, f"{size}×{size}", spec, levels))
    return Experiment("scaling", tuple(variants))


EXPERIMENTS = {e.name: e for e in (_algorithms(), _hyperparameters(), _encoding(), _scaling())}


def quick(experiment: Experiment, episodes: int = 300) -> Experiment:
    """Altyapıyı saniyeler içinde denemek için kısaltılmış sürüm; sonuçları anlamlı değildir."""
    return Experiment(
        experiment.name,
        tuple(
            replace(v, spec=replace(v.spec, config=replace(v.spec.config, episodes=episodes)))
            for v in experiment.variants
        ),
    )
