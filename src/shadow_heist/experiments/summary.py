"""Ham kayıtlardan özet tablolar: her eğitimin ölçümleri, varyant ortalamaları, öğrenme eğrileri."""

import csv
from collections.abc import Iterable
from pathlib import Path

import numpy as np

from shadow_heist.experiments.definitions import Experiment
from shadow_heist.experiments.runner import ESCAPED, RunResult, load_run

WINDOW = 500  # Kayan pencere (bölüm).
TARGET_RATE = 0.8  # "%80'e ulaşma" ölçütü (karar 5.3).
TAIL = 2000  # Eğitim sonu ortalamaları için son bölümler (ε burada en düşük değerinde).
CURVE_STEP = 100  # Öğrenme eğrisinde nokta aralığı (bölüm).


def rolling_mean(values: np.ndarray, window: int = WINDOW) -> np.ndarray:
    """Son `window` bölümün ortalaması; ilk değer pencere dolduğunda (bölüm = window) başlar."""
    if len(values) < window:
        return np.zeros(0)
    total = np.cumsum(np.insert(np.asarray(values, dtype=float), 0, 0.0))
    return (total[window:] - total[:-window]) / window


def episodes_to_target(
    outcome: np.ndarray, target: float = TARGET_RATE, window: int = WINDOW
) -> int | None:
    """Kaçış oranı hedefe ilk kez ulaştığında tamamlanmış bölüm sayısı; ulaşılmadıysa None."""
    reached = np.flatnonzero(rolling_mean(outcome == ESCAPED, window) >= target - 1e-12)
    return int(reached[0]) + window if reached.size else None


def run_metrics(run: RunResult) -> dict[str, float | None]:
    escapes = np.flatnonzero(run.outcome == ESCAPED)
    reached = episodes_to_target(run.outcome)
    evaluation = run.meta["evaluation"]
    return {
        "eval_success": evaluation["success_rate"],
        "eval_detected": evaluation["detection_rate"],
        "eval_timeout": evaluation["timeout_rate"],
        "eval_return": evaluation["mean_return"],
        "eval_steps": evaluation["mean_steps"],
        "train_success_end": float((run.outcome[-TAIL:] == ESCAPED).mean()),
        "train_return_end": float(run.total_reward[-TAIL:].mean()),
        "first_escape": int(escapes[0]) if escapes.size else None,
        "env_steps_to_first_escape": int(run.steps[: escapes[0] + 1].sum())
        if escapes.size
        else None,
        "episodes_to_80": reached,
        # 500'lük pencere kolay haritalarda 500'ün altını gösteremez; 100'lük pencere gösterir.
        "episodes_to_80_window100": episodes_to_target(run.outcome, window=100),
        "env_steps_to_80": int(run.steps[:reached].sum()) if reached else None,
        "cpu_seconds_to_80": float(run.cpu_seconds[reached - 1]) if reached else None,
        "cpu_seconds_total": float(run.cpu_seconds[-1]),
        "states_visited": run.meta["states_visited"],
        "states_possible": run.meta["states_possible"],
        "coverage": run.meta["states_visited"] / run.meta["states_possible"],
    }


def mean_std(values: Iterable[float | None]) -> tuple[float | None, float | None, int]:
    """(ortalama, örneklem standart sapması, kaç eğitimde değer var). None'lar atlanır."""
    known = [v for v in values if v is not None]
    if not known:
        return None, None, 0
    std = float(np.std(known, ddof=1)) if len(known) > 1 else None
    return float(np.mean(known)), std, len(known)


def summarize(experiment: Experiment, seeds: tuple[int, ...], raw_dir: Path, out_dir: Path) -> None:
    """`runs.csv` (eğitim başına), `summary.csv` (varyant başına), `curves.csv` (eğriler)."""
    runs, summary, curves = [], [], []
    for variant in experiment.variants:
        name = {"group": variant.group, "variant": variant.label}
        results = [load_run(raw_dir, spec) for spec in variant.runs(seeds)]
        metrics = [run_metrics(r) for r in results]
        for seed, row in zip(seeds, metrics, strict=True):
            runs.append(name | {"seed": seed} | row)
        line: dict = name | {"level": variant.spec.level, "seeds": len(seeds)}
        line["episodes"] = variant.spec.config.episodes
        for metric in metrics[0]:
            mean, std, n = mean_std(m[metric] for m in metrics)
            line |= {f"{metric}_mean": mean, f"{metric}_std": std}
            if metric in ("first_escape", "episodes_to_80"):
                line[f"{metric}_n"] = n  # Kaç eğitim ulaşabildi (ortalama yalnızca onlardan).
        summary.append(line)
        curves += [name | point for point in _curve(results)]
    out_dir.mkdir(parents=True, exist_ok=True)
    for filename, rows in (("runs", runs), ("summary", summary), ("curves", curves)):
        _write_csv(out_dir / f"{filename}.csv", rows)


def _curve(results: list[RunResult]) -> list[dict]:
    """Seed'ler üzerinden ortalama ± sapma; her CURVE_STEP bölümde bir nokta."""
    success = np.array([rolling_mean(r.outcome == ESCAPED) for r in results])
    returns = np.array([rolling_mean(r.total_reward) for r in results])
    ddof = 1 if len(results) > 1 else 0
    return [
        {
            "episode": WINDOW + i,
            "success_mean": success[:, i].mean(),
            "success_std": success[:, i].std(ddof=ddof),
            "return_mean": returns[:, i].mean(),
            "return_std": returns[:, i].std(ddof=ddof),
        }
        for i in range(0, success.shape[1], CURVE_STEP)
    ]


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.unlink(missing_ok=True)
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _format(v) for k, v in row.items()})


def _format(value) -> object:
    if value is None:
        return ""
    return f"{value:.6g}" if isinstance(value, float) else value


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
