# How to Run Shadow Heist

These steps were written for Windows and PowerShell. Every command is run from the project folder
(the folder that contains `pyproject.toml`).

## 1. Requirements

- **Python 3.12 or newer.** Check with `python --version`.
- **An internet connection for the first setup only.** It is needed to download the Python packages.
  After that, the project runs offline, because the 3D library (Three.js) and the fonts are already in `web/vendor/`.
- **A modern browser** (Chrome, Edge or Firefox).

## 2. Setup (once)

Create a virtual environment in the project folder:

```powershell
python -m venv .venv
```

If more than one Python version is installed and `python` is older than 3.12, use the launcher instead: `py -3.12 -m venv .venv`.

Install the project and its packages into this environment:

```powershell
.venv\Scripts\python -m pip install -e ".[dev]"
```

All commands below call `.venv\Scripts\python` directly, so the environment does not have to be activated.
This also avoids the PowerShell "running scripts is disabled" error that `Activate.ps1` can cause.

## 3. Start the web interface

```powershell
.venv\Scripts\python -m shadow_heist.cli.serve --open
```

The browser opens at `http://127.0.0.1:8000`. The server can only be reached from this computer. To stop it, press **Ctrl+C**
in the terminal. If port 8000 is already in use, add `--port 8001`.

The interface has four tabs:

| Tab | What it does |
|---|---|
| **Train** | Starts a new training run in the browser and shows the agent while it learns. |
| **Episodes** | Replays any episode of a finished training run. The **Compare training stages** button plays the agent from four points of training side by side. |
| **Watch** | Shows the trained agents (Q-learning, DQN, Shortest path, Random) with the same seed, on the training map or on a newly generated museum. The heat map shows the learned state values. |
| **Play** | You control the thief: arrow keys or WASD to move, Space to wait. |

The ☾ / ☀ button in the top bar switches between the dark and the light theme.

## 4. Trained models

The **Episodes** and **Watch** tabs use trained agents from the `models/` folder. The submitted copy of the project
already contains them. If the folder is empty (for example, after cloning the repository from GitHub), the agents can be
trained again:

```powershell
.venv\Scripts\python -m shadow_heist.cli.train --level level_01 --episodes 20000 --seed 0
```

```powershell
.venv\Scripts\python -m shadow_heist.cli.train --level level_02 --episodes 50000 --seed 0
```

On our computer, the first command took about 2 minutes and the second one about 10 minutes. The DQN agent is created by the
generalization experiment, which trains several agents and takes much longer:

```powershell
.venv\Scripts\python -m shadow_heist.cli.experiments run generalization
```

## 5. Tests (optional)

```powershell
.venv\Scripts\python -m pytest
```

All 294 tests should pass. The tests of the browser logic need Node.js: `node --test "web/tests/*.test.js"`.

## 6. Common problems

| Problem | Cause and solution |
|---|---|
| `No module named 'shadow_heist'` | The command was run with the system Python and not with the one in `.venv`. Start the command with `.venv\Scripts\python`, as above. |
| `.venv\Scripts\python` is not found | The setup in section 2 has not been done yet, or the terminal is not in the project folder. |
| The page says that no model has been trained yet | The `models/` folder is empty. See section 4. |
| The browser does not open | Open `http://127.0.0.1:8000` by hand while the server is running. |
