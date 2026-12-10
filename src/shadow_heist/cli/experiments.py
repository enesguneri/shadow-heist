"""Deneyleri koşar, özetler ve grafiklerini çizer.

Kullanım:
    python -m shadow_heist.cli.experiments run all          # tüm deneyler (eksik eğitimler)
    python -m shadow_heist.cli.experiments run algorithms   # tek deney
    python -m shadow_heist.cli.experiments plot all         # yalnızca grafikler
    python -m shadow_heist.cli.experiments run all --quick  # altyapı denemesi (anlamsız sonuçlar)

Çıktılar `results/<deney>/` klasörüne yazılır; ham kayıtlar `results/raw/` altındadır.
Bitmiş eğitimler yeniden koşulmaz; kod değiştiyse `--force` kullanın.
"""

import argparse
import sys
import time

from shadow_heist.experiments import generalization
from shadow_heist.experiments.definitions import EXPERIMENTS, SEEDS, quick
from shadow_heist.experiments.runner import EVAL_EPISODES, RESULTS_DIR, default_workers, execute_all
from shadow_heist.experiments.summary import summarize
from shadow_heist.training.run_files import MODELS_DIR
from shadow_heist.viz.plots import generalization_figure, plot_experiment


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Sprint 5 deneyleri")
    parser.add_argument("command", choices=["run", "plot"])
    parser.add_argument("experiment", choices=["all", *EXPERIMENTS, generalization.NAME])
    parser.add_argument("--workers", type=int, default=default_workers())
    parser.add_argument("--force", action="store_true", help="Bitmiş eğitimleri de yeniden koş")
    parser.add_argument("--quick", action="store_true", help="Çok kısa deneme; sonuçlar anlamsız")
    args = parser.parse_args()

    names = list(EXPERIMENTS) if args.experiment == "all" else [args.experiment]
    experiments = [EXPERIMENTS[n] for n in names if n in EXPERIMENTS]
    with_generalization = args.experiment in ("all", generalization.NAME)
    budget = generalization.QUICK if args.quick else generalization.Budget()
    results, seeds, eval_episodes = RESULTS_DIR, SEEDS, EVAL_EPISODES
    if args.quick:
        experiments = [quick(e, episodes=600) for e in experiments]
        results, seeds, eval_episodes = RESULTS_DIR / "quick", SEEDS[:2], 20
    raw_dir = results / "raw"

    if args.command == "run":
        started = time.perf_counter()

        def report(spec, count, total) -> None:
            print(f"[{count:>3}/{total}] {time.perf_counter() - started:7.1f} sn  {spec.key}")

        specs = [s for e in experiments for v in e.variants for s in v.runs(seeds)]
        n = execute_all(specs, raw_dir, eval_episodes, args.workers, args.force, report)
        print(f"{n} eğitim koşuldu ({time.perf_counter() - started:.1f} sn)")
        for experiment in experiments:
            summarize(experiment, seeds, raw_dir, results / experiment.name)
        if with_generalization:
            out_dir = results / generalization.NAME
            generalization.run(
                raw_dir, out_dir, budget, seeds, args.workers, args.force, on_done=report
            )
            if not args.quick:
                generalization.publish(raw_dir, MODELS_DIR, budget)

    for experiment in experiments:
        for path in plot_experiment(experiment, results / experiment.name, raw_dir):
            print(f"Grafik: {path}")
    if with_generalization:
        print(f"Grafik: {generalization_figure(results / generalization.NAME)}")


if __name__ == "__main__":
    main()
