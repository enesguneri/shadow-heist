"""Sprint 4a-1: REST uç noktaları, mesaj şemaları ve politika haritası testleri."""

import pytest
from fastapi.testclient import TestClient

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.actions import Action
from shadow_heist.env.grid_map import load_level
from shadow_heist.server.app import create_app
from shadow_heist.training.checkpoints import CheckpointStore
from shadow_heist.training.episode_log import save_history
from shadow_heist.training.run_files import RunFiles, RunInfo
from shadow_heist.training.trainer import make_run, train
from shadow_heist.training.value_map import cell_counts, policy_map

LEVEL = load_level("level_01")
CONFIG = TrainConfig(episodes=60, seed=3)
RUN_ID = "level_01_seed3"


def write_run(models_dir, run_id=RUN_ID, complete=True):
    """`train` komutunun yaptığının aynısı: run.json, kontrol noktaları, q_final, history."""
    files = RunFiles(models_dir / run_id)
    files.save_info(RunInfo("level_01", True, CONFIG, 20))
    env, agent = make_run(LEVEL, EnvConfig(), CONFIG)
    store = CheckpointStore(every=20, directory=files.checkpoint_dir)
    history = train(env, agent, CONFIG, checkpoints=store)
    if complete:
        agent.save(files.model_path)
        save_history(files.history_path, history)
    return files, history


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    models_dir = tmp_path_factory.mktemp("models")
    _, history = write_run(models_dir)
    write_run(models_dir, "level_01_seed9", complete=False)
    return models_dir, history


@pytest.fixture(scope="module")
def client(models):
    return TestClient(create_app(models_dir=models[0], web_dir=None))


# ------------------------------------------------------------------ eğitim listesi ve bilgi
def test_lists_runs_and_marks_incomplete(client):
    runs = {r["id"]: r for r in client.get("/api/runs").json()}
    assert runs[RUN_ID]["complete"] is True
    assert runs[RUN_ID]["episodes"] == 60 and runs[RUN_ID]["checkpoint_every"] == 20
    assert runs["level_01_seed9"]["complete"] is False


def test_empty_models_dir_lists_nothing(tmp_path):
    app = create_app(models_dir=tmp_path / "missing", web_dir=None)
    assert TestClient(app).get("/api/runs").json() == []


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_run_detail_contains_map(client):
    data = client.get(f"/api/runs/{RUN_ID}").json()
    assert data["alarm_threshold"] == EnvConfig().guard.alarm_threshold
    grid = data["map"]
    assert grid["rows"][0] == "########" and grid["rows"][2][2] == "~"
    assert grid["start"] == [LEVEL.start.row, LEVEL.start.col]
    assert grid["treasure"] == [LEVEL.treasure.row, LEVEL.treasure.col]


@pytest.mark.parametrize("run_id", ["nope", "..", "level_01_seed3;rm"])
def test_unknown_or_invalid_run_is_404(client, run_id):
    assert client.get(f"/api/runs/{run_id}").status_code == 404


def test_incomplete_run_has_no_history(client):
    response = client.get("/api/runs/level_01_seed9/history")
    assert response.status_code == 404
    assert "incomplete" in response.json()["detail"]


# ------------------------------------------------------------------ bölüm özetleri
def test_history_is_columnar_and_matches_csv(client, models):
    _, history = models
    data = client.get(f"/api/runs/{RUN_ID}/history").json()
    assert len(data["outcome"]) == 60
    assert data["outcome"][17] == history[17].outcome.value
    assert data["total_reward"][17] == history[17].total_reward
    assert data["epsilon"][59] == history[59].epsilon


# ------------------------------------------------------------------ bölüm yeniden üretimi
@pytest.mark.parametrize("episode", [0, 33, 59])
def test_episode_matches_training_summary(client, models, episode):
    """Sunucunun yeniden ürettiği bölüm, eğitimdeki özetle birebir aynı olmalı."""
    _, history = models
    data = client.get(f"/api/runs/{RUN_ID}/episodes/{episode}").json()
    original = history[episode]
    assert data["outcome"] == original.outcome.value
    assert data["total_reward"] == original.total_reward
    assert data["steps"] == original.steps
    assert len(data["frames"]) == original.steps + 1
    assert data["frames"][-1]["total_reward"] == pytest.approx(original.total_reward)


def test_episode_frames_follow_the_schema(client):
    data = client.get(f"/api/runs/{RUN_ID}/episodes/33").json()
    assert data["actions"] == ["UP", "DOWN", "LEFT", "RIGHT", "WAIT"]
    first, second = data["frames"][0], data["frames"][1]
    assert first["action"] is None and first["step"] == 0
    assert second["action"] in data["actions"] and len(second["q_values"]) == 5
    assert second["guard"]["facing"] in {"NORTH", "EAST", "SOUTH", "WEST"}
    assert second["guard"]["mode"] in {"PATROL", "INVESTIGATE"}


def test_episode_maps_are_from_before_the_episode(client):
    """Bölüm 0'ın başında Q-tablosu boştur: ısı haritasında bilinen hiçbir hücre olmamalı."""
    maps = client.get(f"/api/runs/{RUN_ID}/episodes/0").json()["maps"]
    for phase in ("before", "after"):
        assert all(v is None for row in maps[phase]["value"] for v in row)
        assert all(n == 0 for row in maps[phase]["visits"] for n in row)
    later = client.get(f"/api/runs/{RUN_ID}/episodes/40").json()["maps"]
    assert any(v is not None for row in later["before"]["value"] for v in row)


@pytest.mark.parametrize("episode", [60, 1000])
def test_episode_out_of_range_is_404(client, episode):
    assert client.get(f"/api/runs/{RUN_ID}/episodes/{episode}").status_code == 404


def test_negative_episode_is_404(client):
    assert client.get(f"/api/runs/{RUN_ID}/episodes/-1").status_code == 404


def test_missing_checkpoint_gives_readable_error(tmp_path):
    files, _ = write_run(tmp_path)
    (files.checkpoint_dir / "ep_0000020.npz").unlink()
    client = TestClient(create_app(models_dir=tmp_path, web_dir=None))
    response = client.get(f"/api/runs/{RUN_ID}/episodes/25")
    assert response.status_code == 500
    assert "checkpoint" in response.json()["detail"]
    assert client.get(f"/api/runs/{RUN_ID}/episodes/45").status_code == 200  # diğerleri çalışır


def test_final_value_map(client):
    maps = client.get(f"/api/runs/{RUN_ID}/value-map").json()
    wall = maps["after"]["value"][0][0]
    assert wall is None and maps["after"]["policy"][0][0] is None


# ------------------------------------------------------------------ politika haritası
def test_policy_map_is_visit_weighted():
    agent = QLearningAgent(seed=0)
    a, b = (1, 2, 0, 0, 0, 0, 0), (1, 2, 0, 1, 1, 2, 1)  # aynı hücre, farklı gardiyan durumu
    agent.q_values(a)[:] = [10, 0, 0, 0, 0]  # tek başına UP der
    agent.q_values(b)[:] = [0, 0, 0, 5, 0]  # tek başına RIGHT der
    agent.visits.update({a: 1, b: 3})  # ortalama: UP 10/4 = 2.5, RIGHT 15/4 = 3.75 → RIGHT
    policy = policy_map(agent, LEVEL, has_item=False)
    assert policy[1, 2] == Action.RIGHT
    assert policy[0, 0] == -1  # duvar
    assert policy_map(agent, LEVEL, has_item=True)[1, 2] == -1  # diğer faz


def test_cell_counts():
    agent = QLearningAgent(seed=0)
    for key, count in [((1, 2, 0, 0, 0, 0, 0), 4), ((1, 2, 0, 1, 0, 0, 0), 6)]:
        agent.q_values(key)
        agent.visits[key] = count
    agent.q_values((1, 3, 0, 0, 0, 0, 0))  # ziyaret edilmemiş: sayılmaz
    visits, states = cell_counts(agent, LEVEL, has_item=False)
    assert visits[1, 2] == 10 and states[1, 2] == 2
    assert visits[1, 3] == 0 and states[1, 3] == 0


# ------------------------------------------------------------------ web dosyaları
def test_web_files_are_always_revalidated(tmp_path):
    """Tarayıcı eski arayüzü göstermemeli: her dosyada no-cache, değişmeyen dosyada 304."""
    (tmp_path / "index.html").write_text("<p>v1</p>", encoding="utf-8")
    (tmp_path / "main.js").write_text("export {};", encoding="utf-8")
    client = TestClient(create_app(models_dir=tmp_path, web_dir=tmp_path))
    for url in ("/", "/main.js"):
        first = client.get(url)
        assert first.status_code == 200 and first.headers["cache-control"] == "no-cache"
        again = client.get(url, headers={"If-None-Match": first.headers["etag"]})
        assert again.status_code == 304 and again.headers["cache-control"] == "no-cache"
    (tmp_path / "main.js").write_text("export const version = 2;", encoding="utf-8")
    changed = client.get("/main.js", headers={"If-None-Match": first.headers["etag"]})
    assert changed.status_code == 200 and "version = 2" in changed.text
