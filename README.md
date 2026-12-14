# 🕵️ Shadow Heist

**Stealth Game with Q-Learning: Stealing an Object Undetected from a Reactive Security Guard**

A project for the *Introduction to Artificial Intelligence* course. In a grid-based museum, a thief agent learns by
trial and error with **Q-Learning** to steal the treasure and escape without being caught by a reactive and stochastic
security guard.

Detailed design and sprint plan: [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md)

Concept notes and sprint logs: [docs/](docs/README.md) (the documents in `docs/` are in Turkish)

## Setup

Requires Python 3.12. Step-by-step setup and run instructions: [HOW_TO_RUN.md](HOW_TO_RUN.md)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -e ".[dev]"
```

## Tests and Code Quality

```bash
pytest
ruff check .
node --test "web/tests/*.test.js"
```

## Results

Escape rate with exploration turned off (1,000 episodes; for the learning agents, mean ± standard deviation of 5 seeds):

| Agent | level_01 (8×8) | level_02 (12×12) |
|---|---|---|
| **Q-learning** | **94.8 ± 0.9%** | **96.7 ± 1.6%** |
| SARSA | 92.1 ± 3.1% | 96.4 ± 1.6% |
| Shortest path (ignores the guard) | 19.9% | 21.0% |
| Random | 0.1% | 0.0% |

![Learning curves](results/algorithms/learning_curves.png)

- No clear difference was found between Q-learning and SARSA.
- **State encoding:** keeping the exact position of the guard is better on the small map, and the bucketed relative
  position is better on the large map.
- **Map size:** without the guard, the experience needed for the first escape grows quickly as the map gets larger. With
  the guard, larger maps are easier, because they leave more room to hide.

### On unseen maps

The Q-table only knows the map it was trained on. With a map-independent view and a neural network (DQN, written by hand
with NumPy), the agent escapes in **71.4 ± 1.9%** of the episodes on 20 museums it never saw during training (the
memorizing table 0%, a table with the same view 41.3%).

![Unseen maps](results/generalization/unseen_maps.png)

All experiments, charts and discussion: [sprint-5.md](docs/sprints/sprint-5.md), [sprint-6.md](docs/sprints/sprint-6.md). To reproduce them:

```bash
python -m shadow_heist.cli.experiments run all
```

## Project Status

| Sprint | Content | Status |
|---|---|---|
| 0 | Project skeleton | ✅ |
| 1 | Environment core | ✅ |
| 2 | Reactive guard | ✅ |
| 3a | Q-Learning agent and training | ✅ |
| 3b | Infrastructure for monitoring learning | ✅ |
| 4a-1 | Server foundation + Episode viewer | ✅ |
| 4a-2 | Trained agent + Human modes | ✅ |
| 4a-3 | Live training | ✅ |
| 4b | Visual polish | ✅ |
| 4c | Game look (characters, museum) | ✅ |
| 5 | Experiments and charts | ✅ |
| 6 | Agent that plays unseen maps (DQN) | ✅ |
| 4d | Simpler interface and light mode | ✅ |
| 4e | Comparing training stages, realistic textures | ✅ |
| – | Report and presentation | ⏳ |

## Training and Evaluation

```bash
python -m shadow_heist.cli.train --level level_01 --episodes 20000 --seed 0
python -m shadow_heist.cli.evaluate --run level_01_seed0
python -m shadow_heist.cli.replay --run models/level_01_seed0 --first escaped
```

## Web Interface

```bash
python -m shadow_heist.cli.serve --open
```

The browser opens `http://127.0.0.1:8000` (it can only be reached from this computer). In the *Train* tab, a training run
is started from the browser and watched while it learns (Watch / Sample / Full speed); the result is written to the same
folder as with the `train` command. In the *Episodes* tab, any episode of a finished run under `models/` is rebuilt from a
checkpoint and played in the 3D scene; the *Compare training stages* button plays the agent from four moments of training
(start, 10%, 30%, end) side by side on the same episode. In the *Watch* tab, the Q-learning, DQN, Shortest path and Random
agents are compared with the same seed, optionally on a museum that was never seen before; in the *Play* tab, the thief is
controlled with the keyboard (arrows / WASD, Space = wait), and the advice of the trained agent can be shown. The ☀ / ☾
button in the top bar switches between the light and the dark theme (the choice is remembered).
No internet connection is needed: Three.js 0.187.0 (MIT) and the IBM Plex fonts (OFL) are in `web/vendor/`, together with
their licenses. The floor, wall and fabric textures and the paintings in `web/assets/textures/` are original images
generated with the Antigravity CLI.
