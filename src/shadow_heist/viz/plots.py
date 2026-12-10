"""Rapor grafikleri (Matplotlib; beyaz arka plan, İngilizce etiketler).

Grafikler yalnızca özet CSV'lerinden ve kaydedilmiş Q-tablosundan çizilir; hiçbir şey eğitilmez.
Renkler uygulamanın camgöbeği/kehribar paletinden, renk körlüğü ve kontrast denetiminden geçecek
biçimde koyulaştırıldı. İki seçenek karşılaştırılırken iki farklı renk, sıralı değerlerde
(ör. α = 0.05 < 0.1 < 0.3) tek rengin açıktan koyuya tonları kullanılır.
"""

from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")  # Pencere açmadan dosyaya çizer.
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.ticker import FuncFormatter, PercentFormatter  # noqa: E402

from shadow_heist.agents.q_learning_agent import QLearningAgent  # noqa: E402
from shadow_heist.env.actions import ACTION_DELTAS, Action  # noqa: E402
from shadow_heist.env.grid_map import GridMap, load_level  # noqa: E402
from shadow_heist.experiments.definitions import Experiment, RunSpec  # noqa: E402
from shadow_heist.experiments.summary import TARGET_RATE, WINDOW, read_csv  # noqa: E402
from shadow_heist.training.value_map import policy_map, value_map  # noqa: E402

PAIR = ("#0086A0", "#C2710C")
RAMPS = {3: ("#5FB4C6", "#0086A0", "#004E60"), 4: ("#7CC1D0", "#3A9FB6", "#00758C", "#00475A")}
INK, MUTED, GRID = "#1B232D", "#5B6675", "#E3E6EA"
HEAT = LinearSegmentedColormap.from_list("heat", ["#C8463D", "#ECEEF0", "#0086A0"])

LABELS = {
    "q-learning": "Q-learning",
    "sarsa": "SARSA",
    "bucketed": "Bucketed position",
    "exact": "Exact position",
    "alpha": "Learning rate α",
    "gamma": "Discount factor γ",
    "epsilon_decay_fraction": "Exploration decay (share of training)",
    "no_guard": "Guard off",
    "guard": "Guard on",
    "level_01": "level_01 (8×8)",
    "level_02": "level_02 (12×12)",
}
ORDERED = {"hyperparameters", "scaling"}  # Seçenekleri sıralı değerler olan deneyler.

STYLE = {
    "font.family": "sans-serif",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.labelcolor": MUTED,
    "axes.edgecolor": GRID,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "text.color": INK,
    "legend.frameon": False,
    "lines.linewidth": 2,
    "lines.solid_capstyle": "round",
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
}


def label(name: str) -> str:
    return LABELS.get(name, name)


def colors_for(experiment: Experiment, variants: list[str]) -> dict[str, str]:
    """Renk seçeneğe bağlıdır; panelden panele değişmez."""
    if experiment.name in ORDERED:
        return dict(zip(variants, RAMPS[len(variants)], strict=True))
    return dict(zip(variants, PAIR, strict=True))


def plot_experiment(experiment: Experiment, out_dir: Path, raw_dir: Path) -> list[Path]:
    with plt.rc_context(STYLE):
        paths = [learning_curves(experiment, out_dir), evaluation_dots(experiment, out_dir)]
        if experiment.name == "algorithms":
            variant = next(v for v in experiment.variants if v.group == "level_02")
            paths.append(policy_figure(variant.spec, raw_dir, out_dir))
        if experiment.name == "scaling":
            paths.append(experience_by_size(experiment, out_dir))
    return paths


def _groups(experiment: Experiment) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for v in experiment.variants:
        groups.setdefault(v.group, []).append(v.label)
    return groups


def _save(fig, path: Path) -> Path:
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path


def learning_curves(experiment: Experiment, out_dir: Path) -> Path:
    """Panel başına bir grup: son WINDOW bölümün kaçış oranı, ortalama ± 1 sapma."""
    rows = read_csv(out_dir / "curves.csv")
    groups = _groups(experiment)
    fig, axes = plt.subplots(
        1, len(groups), figsize=(3.6 * len(groups) + 0.6, 3.2), sharey=True, squeeze=False
    )
    for ax, (group, variants) in zip(axes[0], groups.items(), strict=True):
        colors = colors_for(experiment, variants)
        for variant in variants:
            points = [r for r in rows if r["group"] == group and r["variant"] == variant]
            x = np.array([float(r["episode"]) for r in points])
            mean = np.array([float(r["success_mean"]) for r in points])
            std = np.array([float(r["success_std"]) for r in points])
            ax.fill_between(
                x,
                np.clip(mean - std, 0, 1),
                np.clip(mean + std, 0, 1),
                color=colors[variant],
                alpha=0.15,
                linewidth=0,
            )
            ax.plot(x, mean, color=colors[variant], label=label(variant))
        ax.axhline(TARGET_RATE, color=MUTED, linewidth=0.8)
        if group == "no_guard":
            ax.set_xlim(0, 2000)  # sonrası her boyutta %100: ayrıntı baştaki yükseliştedir
        ax.set(title=label(group), xlabel="Training episode", ylim=(0, 1), xlim=(0, None))
        ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:g}K" if v else "0"))
        ax.legend(loc="lower right", fontsize=8)
    axes[0][0].set_ylabel(f"Escape rate (last {WINDOW} episodes)")
    fig.tight_layout()
    return _save(fig, out_dir / "learning_curves.png")


def evaluation_dots(experiment: Experiment, out_dir: Path) -> Path:
    """Keşif kapalı değerlendirme: her seed bir nokta, çizgi ortalama."""
    rows = read_csv(out_dir / "runs.csv")
    groups = _groups(experiment)
    count = sum(len(v) for v in groups.values())
    fig, axes = plt.subplots(
        1, len(groups), figsize=(0.75 * count + 1.6 * len(groups), 3.2), sharey=True, squeeze=False
    )
    for ax, (group, variants) in zip(axes[0], groups.items(), strict=True):
        colors = colors_for(experiment, variants)
        names = []  # Eksen yazısı: seçeneğin adı ve altında ortalaması
        for i, variant in enumerate(variants):
            values = [
                float(r["eval_success"])
                for r in rows
                if r["group"] == group and r["variant"] == variant
            ]
            spread = np.linspace(-0.14, 0.14, len(values)) if len(values) > 1 else [0.0]
            ax.plot(
                i + np.array(spread),
                values,
                "o",
                color=colors[variant],
                markersize=6,
                markeredgecolor="white",
                markeredgewidth=0.8,
            )
            mean = float(np.mean(values))
            ax.plot([i - 0.28, i + 0.28], [mean, mean], color=INK, linewidth=1.5)
            name = label(variant).replace(" ", "\n", 1)
            names.append(f"{name}\n{mean:.1%}")
        ax.set_xticks(range(len(variants)), names)
        ax.set(title=label(group), xlim=(-0.5, len(variants) - 0.5))
        ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.grid(axis="x", visible=False)
    axes[0][0].set_ylabel("Escape rate (1,000 greedy episodes)")
    fig.tight_layout()
    return _save(fig, out_dir / "evaluation.png")


def experience_by_size(experiment: Experiment, out_dir: Path) -> Path:
    """Harita boyutu → gereken deneyim. Her nokta bir harita, çizgi ortalama."""
    rows = read_csv(out_dir / "runs.csv")
    panels = [
        ("no_guard", "first_escape", "Guard off: first escape", "Training episode"),
        (
            "no_guard",
            "episodes_to_80_window100",
            "Guard off: reaching 80%",
            "Training episode (last 100 ≥ 80%)",
        ),
        ("guard", "states_visited", "Guard on: states learned", "States in the Q-table"),
    ]
    fig, axes = plt.subplots(1, len(panels), figsize=(10.2, 3.2))
    for ax, (group, metric, title, unit) in zip(axes, panels, strict=True):
        variants = _groups(experiment)[group]
        colors = colors_for(experiment, variants)
        names = []
        for i, variant in enumerate(variants):
            values = [
                float(r[metric])
                for r in rows
                if r["group"] == group and r["variant"] == variant and r[metric]
            ]
            if not values:
                names.append(f"{variant}\nnot reached")
                continue
            ax.plot(
                i + np.linspace(-0.14, 0.14, len(values)),
                values,
                "o",
                color=colors[variant],
                markersize=6,
                markeredgecolor="white",
                markeredgewidth=0.8,
            )
            mean = float(np.mean(values))
            ax.plot([i - 0.28, i + 0.28], [mean, mean], color=INK, linewidth=1.5)
            names.append(f"{variant}\n{mean:,.0f}")
        ax.set_xticks(range(len(variants)), names)
        ax.set(title=title, ylabel=unit, xlim=(-0.5, len(variants) - 0.5), ylim=(0, None))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
        ax.grid(axis="x", visible=False)
    fig.tight_layout()
    return _save(fig, out_dir / "experience_by_size.png")


METHODS = {
    "dqn": ("DQN", PAIR[0]),
    "table": ("Q-table,\nmany maps", PAIR[1]),
    "memorizer": ("Q-table,\none map", "#7A8594"),
    "shortest-path": ("Shortest\npath", "#7A8594"),
    "random": ("Random", "#7A8594"),
}


def generalization_figure(out_dir: Path) -> Path:
    """Görülmemiş haritalarda kaçış: solda eğitim boyunca, sağda eğitim sonunda."""
    curves, runs, summary = (
        read_csv(out_dir / f"{name}.csv") for name in ("curves", "runs", "summary")
    )
    with plt.rc_context(STYLE):
        fig, (left, right) = plt.subplots(
            1, 2, figsize=(9.4, 3.4), sharey=True, width_ratios=(1.25, 1)
        )
        for method in ("dqn", "table"):
            name, color = METHODS[method]
            rows = [r for r in curves if r["method"] == method]
            seeds = sorted({r["seed"] for r in rows})
            series = [[r for r in rows if r["seed"] == s] for s in seeds]
            count = min(len(s) for s in series)
            steps = np.array([float(r["step"]) for r in series[0][:count]])
            rates = np.array([[float(r["unseen"]) for r in s[:count]] for s in series])
            mean, std = rates.mean(axis=0), rates.std(axis=0, ddof=1 if len(series) > 1 else 0)
            low, high = np.clip(mean - std, 0, 1), np.clip(mean + std, 0, 1)
            left.fill_between(steps, low, high, color=color, alpha=0.15, linewidth=0)
            left.plot(steps, mean, color=color, label=name.replace("\n", " "))
        left.set(title="During training", xlabel="Environment steps", xlim=(0, None), ylim=(0, 1))
        left.set_ylabel("Escape rate on 20 unseen maps")
        left.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1e6:g}M" if v else "0"))
        left.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        left.legend(loc="upper left", fontsize=8)

        names = []
        for i, (method, (name, color)) in enumerate(METHODS.items()):
            values = [float(r["unseen"]) for r in runs if r["method"] == method]
            if not values:
                values = [float(r["unseen_mean"]) for r in summary if r["method"] == method]
            spread = np.linspace(-0.14, 0.14, len(values)) if len(values) > 1 else np.zeros(1)
            right.plot(
                i + spread,
                values,
                "o",
                color=color,
                markersize=6,
                markeredgecolor="white",
                markeredgewidth=0.8,
            )
            mean = float(np.mean(values))
            right.plot([i - 0.28, i + 0.28], [mean, mean], color=INK, linewidth=1.5)
            names.append(f"{name}\n{mean:.0%}")
        right.set_xticks(range(len(names)), names, fontsize=8)
        right.set(title="After training", xlim=(-0.5, len(names) - 0.5))
        right.grid(axis="x", visible=False)
        fig.tight_layout()
        return _save(fig, out_dir / "unseen_maps.png")


def policy_figure(spec: RunSpec, raw_dir: Path, out_dir: Path) -> Path:
    """Öğrenilmiş değerler ve en iyi eylemler: hazineden önce ve sonra."""
    grid = load_level(spec.level)
    agent = QLearningAgent.load(raw_dir / f"{spec.key}-q.npz")
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 4.2), layout="constrained")
    for ax, has_item, title in zip(
        axes,
        (False, True),
        ("Before: heading to the treasure (T)", "After: heading to the exit (E)"),
        strict=True,
    ):
        image = _draw_policy(ax, agent, grid, has_item)
        ax.set_title(title)
    bar = fig.colorbar(image, ax=axes, shrink=0.8, pad=0.02)
    bar.set_label("State value V, averaged per cell", color=MUTED)
    bar.outline.set_visible(False)
    return _save(fig, out_dir / f"policy_{spec.level}.png")


def _draw_policy(ax, agent: QLearningAgent, grid: GridMap, has_item: bool):
    values = value_map(agent, grid, has_item)
    image = ax.imshow(values, cmap=HEAT, vmin=-200, vmax=200)
    policy = policy_map(agent, grid, has_item)
    for r in range(grid.height):
        for c in range(grid.width):
            if grid.tiles[r][c].value == "#":
                ax.add_patch(plt.Rectangle((c - 0.5, r - 0.5), 1, 1, color="#3B4452"))
            elif policy[r, c] == int(Action.WAIT):
                ax.plot(c, r, "o", color=INK, markersize=3)
            elif policy[r, c] >= 0:
                dr, dc = ACTION_DELTAS[Action(policy[r, c])]
                ax.annotate(
                    "",
                    (c + 0.32 * dc, r + 0.32 * dr),
                    (c - 0.32 * dc, r - 0.32 * dr),
                    arrowprops={"arrowstyle": "-|>", "color": INK, "linewidth": 1},
                )
    # Hedef hücrede evre biter, öğrenilecek değer yoktur: haritadaki harfiyle gösterilir.
    target, letter = (grid.start, "E") if has_item else (grid.treasure, "T")
    ax.text(target.col, target.row, letter, ha="center", va="center", fontsize=11, weight="bold")
    ax.set(xticks=[], yticks=[])
    ax.grid(visible=False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    return image
