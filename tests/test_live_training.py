"""Sprint 4a-3: canlı eğitim (arka plan iş parçacığı, kontroller, kayıt, WebSocket)."""

import time

import numpy as np
import pytest
from fastapi.testclient import TestClient

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.server.app import create_app
from shadow_heist.server.protocol import (
    LiveMapsMessage,
    LiveProgressMessage,
    LiveSnapshotMessage,
    LiveStatus,
)
from shadow_heist.training.episode_log import load_history
from shadow_heist.training.run_files import RunFiles
from test_server import CONFIG, write_run

RUN_ID = "level_01_seed3"  # CONFIG ile aynı seed: write_run eğitimiyle karşılaştırılır
REQUEST = {"level": "level_01", "episodes": CONFIG.episodes, "seed": CONFIG.seed}


@pytest.fixture
def app_dir(tmp_path):
    client = TestClient(create_app(tmp_path, web_dir=None, checkpoint_every=20, eval_episodes=5))
    yield client, tmp_path
    status = client.get("/api/training").json()
    if status and status["state"] in ("running", "paused"):
        client.post("/api/training/stop")  # Arka planda eğitim kalmasın
        wait_for(client, lambda s: s["state"] not in ("running", "paused", "evaluating"))


def wait_for(client, condition, timeout=30.0):
    """Arka plandaki eğitim koşulu sağlayana kadar durumu yoklar."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status = client.get("/api/training").json()
        if status is not None and condition(status):
            return status
        time.sleep(0.02)
    raise AssertionError(f"Timed out; last status: {status}")


def start(client, **overrides):
    response = client.post("/api/training", json={**REQUEST, **overrides})
    assert response.status_code == 200, response.text
    return response.json()


def finished(status):
    return status["state"] in ("finished", "stopped", "failed")


# ------------------------------------------------------------------ başlatma formu
def test_levels_offer_both_maps_with_default_episodes(app_dir):
    client, _ = app_dir
    levels = {lv["map"]["name"]: lv for lv in client.get("/api/levels").json()}
    assert levels["level_01"]["default_episodes"] == 20_000
    assert levels["level_02"]["default_episodes"] == 50_000
    assert levels["level_02"]["map"]["width"] == 12


def test_target_reports_whether_the_folder_exists(app_dir):
    client, models = app_dir
    params = {"level": "level_01", "seed": 3}
    assert client.get("/api/training/target", params=params).json()["exists"] is False
    write_run(models)
    target = client.get("/api/training/target", params=params).json()
    assert target == {"run_id": RUN_ID, "exists": True, "episodes": 60, "stopped_at": None}
    no_guard = client.get("/api/training/target", params={**params, "guard_enabled": False}).json()
    assert no_guard["run_id"] == "level_01_noguard_seed3"
    unknown = client.get("/api/training/target", params={"level": "level_99", "seed": 0})
    assert unknown.status_code == 404


@pytest.mark.parametrize(
    "change",
    [{"episodes": 0}, {"seed": -1}, {"speed": "fast"}, {"sample_every": 50}, {"level": None}],
)
def test_invalid_start_request_is_422(app_dir, change):
    client, _ = app_dir
    assert client.post("/api/training", json={**REQUEST, **change}).status_code == 422


def test_unknown_level_is_404(app_dir):
    client, _ = app_dir
    assert client.post("/api/training", json={**REQUEST, "level": "level_99"}).status_code == 404


def test_controls_without_a_training_are_404(app_dir):
    client, _ = app_dir
    assert client.get("/api/training").json() is None
    assert client.post("/api/training/pause").status_code == 404
    assert client.get("/api/training/sample").status_code == 404


# ------------------------------------------------------------------ kayıt ve tekrarlanabilirlik
def test_live_training_matches_the_train_command(app_dir, tmp_path_factory):
    """Aynı seed ile canlı eğitim, `train` komutuyla aynı Q-tablosunu ve özetleri üretmeli."""
    client, models = app_dir
    start(client, speed="sample", sample_every=100)
    status = wait_for(client, finished)
    assert status["state"] == "finished" and status["done"] == 60

    reference, history = write_run(tmp_path_factory.mktemp("reference"))
    live_files = RunFiles(models / RUN_ID)
    live_agent = QLearningAgent.load(live_files.model_path)
    reference_agent = QLearningAgent.load(reference.model_path)
    assert live_agent.q_table.keys() == reference_agent.q_table.keys()
    for state, values in reference_agent.q_table.items():
        np.testing.assert_array_equal(live_agent.q_table[state], values)
    assert load_history(live_files.history_path) == history
    assert sorted(p.name for p in live_files.checkpoint_dir.iterdir()) == [
        "ep_0000000.npz",
        "ep_0000020.npz",
        "ep_0000040.npz",
    ]


def test_finished_training_is_evaluated_and_listed(app_dir):
    client, models = app_dir
    start(client, speed="full")
    status = wait_for(client, finished)
    assert [row["agent"] for row in status["evaluation"]] == [
        "q-learning",
        "shortest-path",
        "random",
    ]
    assert all(row["episodes"] == 5 for row in status["evaluation"])
    assert (models / RUN_ID / "evaluation.json").exists()
    run = {r["id"]: r for r in client.get("/api/runs").json()}[RUN_ID]
    assert run["complete"] is True and run["stopped_at"] is None
    assert client.get(f"/api/runs/{RUN_ID}/episodes/33").status_code == 200


def test_sample_mode_records_every_kth_episode(app_dir):
    client, _ = app_dir
    start(client, speed="sample", sample_every=100)
    wait_for(client, finished)
    sample = client.get("/api/training/sample").json()
    assert sample["episode"] == 0  # 60 bölümde yalnızca bölüm 0, 100'ün katı
    assert len(sample["frames"]) == sample["steps"] + 1
    assert len(sample["frames"][1]["q_values"]) == 5


def test_full_speed_records_nothing(app_dir):
    client, _ = app_dir
    start(client, speed="full")
    status = wait_for(client, finished)
    assert status["latest_sample"] is None
    assert client.get("/api/training/sample").status_code == 404


# ------------------------------------------------------------------ kontroller (karar 2.3)
def test_watch_pause_resume_stop_flow(app_dir):
    """Watch modunda eğitim her bölümden sonra tarayıcıyı bekler; akış adım adım test edilir."""
    client, models = app_dir
    start(client, speed="watch")
    status = wait_for(client, lambda s: s["waiting_for_viewer"])
    assert status["latest_sample"] == 0 and status["done"] == 1

    assert client.post("/api/training/pause").json()["state"] == "paused"
    assert client.post("/api/training/pause").status_code == 409  # zaten duraklatılmış
    assert client.post("/api/training/resume").json()["state"] == "running"

    client.post("/api/training/advance", params={"episode": 0})
    status = wait_for(client, lambda s: s["latest_sample"] == 1 and s["waiting_for_viewer"])
    client.post("/api/training/advance", params={"episode": 0})  # geç kalmış eski istek
    time.sleep(0.3)
    assert client.get("/api/training").json()["latest_sample"] == 1  # bölüm 1 atlanmadı

    assert client.post("/api/training/stop").status_code == 200
    status = wait_for(client, finished)
    assert status["state"] == "stopped" and status["done"] == 2 and status["evaluation"] is None
    assert client.post("/api/training/stop").status_code == 409

    # Karar 2.3: yarım kaldığı işaretlenir; kaydedilen bölümler yeniden simülasyonla açılabilir.
    run = {r["id"]: r for r in client.get("/api/runs").json()}[RUN_ID]
    assert run["stopped_at"] == 2 and run["episodes"] == 60
    assert RunFiles(models / RUN_ID).load_info().stopped_at == 2
    assert len(client.get(f"/api/runs/{RUN_ID}/history").json()["outcome"]) == 2
    assert client.get(f"/api/runs/{RUN_ID}/episodes/1").status_code == 200
    assert client.get(f"/api/runs/{RUN_ID}/episodes/2").status_code == 404


def test_leaving_watch_mode_releases_the_training(app_dir):
    client, _ = app_dir
    start(client, speed="watch")
    wait_for(client, lambda s: s["waiting_for_viewer"])
    response = client.put("/api/training/speed", json={"speed": "full"})
    assert response.json()["speed"] == "full"
    assert wait_for(client, finished)["state"] == "finished"
    assert client.put("/api/training/speed", json={"speed": "watch"}).status_code == 409


def test_second_training_is_rejected_while_one_runs(app_dir):
    client, _ = app_dir
    start(client, speed="watch")
    wait_for(client, lambda s: s["waiting_for_viewer"])
    response = client.post("/api/training", json={**REQUEST, "seed": 4})
    assert response.status_code == 409 and "still running" in response.json()["detail"]


# ------------------------------------------------------------------ üzerine yazma (karar 2.4)
def test_existing_folder_needs_confirmation(app_dir):
    client, models = app_dir
    files, _ = write_run(models)
    (files.directory / "evaluation.json").write_text("{}", encoding="utf-8")
    response = client.post("/api/training", json=REQUEST)
    assert response.status_code == 409 and "already exists" in response.json()["detail"]
    assert files.model_path.exists()  # Onaysız istek hiçbir şeyi silmedi

    start(client, speed="watch", overwrite=True)
    wait_for(client, lambda s: s["waiting_for_viewer"])
    assert not files.model_path.exists() and not files.history_path.exists()
    assert not (files.directory / "evaluation.json").exists()  # Eski eğitimden hiçbir şey kalmadı
    assert RunFiles(files.directory).load_info().train.episodes == 60


# ------------------------------------------------------------------ WebSocket (karar 8.1)
def test_websocket_without_training_sends_an_empty_snapshot(app_dir):
    client, _ = app_dir
    with client.websocket_connect("/ws/training") as socket:
        snapshot = LiveSnapshotMessage.model_validate(socket.receive_json())
        assert snapshot.status is None and snapshot.points == []


def test_websocket_messages_follow_the_schema(app_dir):
    client, _ = app_dir
    models = {
        "snapshot": LiveSnapshotMessage,
        "progress": LiveProgressMessage,
        "maps": LiveMapsMessage,
    }
    start(client, speed="watch")
    wait_for(client, lambda s: s["waiting_for_viewer"])
    seen = []
    with client.websocket_connect("/ws/training") as socket:
        first = LiveSnapshotMessage.model_validate(socket.receive_json())
        assert first.status.state == "running" and first.status.latest_sample == 0
        client.put("/api/training/speed", json={"speed": "full"})
        points = len(first.points)
        while True:
            data = socket.receive_json()
            message = models[data["type"]].model_validate(data)
            seen.append(data["type"])
            if isinstance(message, LiveProgressMessage):
                points += len(message.points)
                if message.status.state == "finished":
                    break
    assert "maps" in seen and "progress" in seen
    assert points == 60  # 60 bölüm: her bölüm bir grafik noktası, hiçbiri iki kez gönderilmedi
    status = LiveStatus.model_validate(client.get("/api/training").json())
    assert status.window.size == 60 and status.evaluation is not None
