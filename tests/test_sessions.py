"""Sprint 4a-2: Trained agent (ajan oynatma), Human (insan oyunu), tavsiye ve değerlendirme."""

import json
import typing

import pytest
from fastapi.testclient import TestClient

from shadow_heist.agents.dqn_agent import DQNAgent
from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.agents.shortest_path_agent import ShortestPathAgent
from shadow_heist.config import DQNConfig, EnvConfig
from shadow_heist.env.actions import Action
from shadow_heist.env.state_encoder import encode
from shadow_heist.env.stealth_env import StealthEnv
from shadow_heist.server.app import create_app
from shadow_heist.server.protocol import ActionName, AgentName
from shadow_heist.server.runs import RunRepository, stage_episodes
from shadow_heist.server.sessions import GameNotFound, HumanGames, advice
from shadow_heist.training.checkpoints import CheckpointStore, load_checkpoint
from shadow_heist.training.evaluator import EVAL_SEED, evaluate
from shadow_heist.training.generalization import museum
from shadow_heist.training.rollout import run_episode
from shadow_heist.training.run_files import DQN_INFO, DQN_WEIGHTS
from test_server import LEVEL, RUN_ID, write_run

AGENTS = list(typing.get_args(AgentName))


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    models_dir = tmp_path_factory.mktemp("models")
    files, _ = write_run(models_dir)
    write_run(models_dir, "level_01_seed9", complete=False)
    DQNAgent(DQNConfig(hidden=(16,), seed=1)).save(models_dir / DQN_WEIGHTS)  # eğitilmemiş ağ yeter
    info = {"unseen_success": 0.7, "maps": 20, "episodes": 1000}
    (models_dir / DQN_INFO).write_text(json.dumps(info), encoding="utf-8")
    return models_dir, files


@pytest.fixture(scope="module")
def client(models):
    return TestClient(create_app(models_dir=models[0], web_dir=None))


def play(client, agent, seed, museum=None):
    request = {"run": RUN_ID, "agent": agent, "seed": seed, "museum": museum}
    response = client.post("/api/play", json=request)
    assert response.status_code == 200, response.text
    return response.json()


def new_game(client, seed=5, advice=False):
    response = client.post("/api/human", json={"run": RUN_ID, "seed": seed, "advice": advice})
    assert response.status_code == 200, response.text
    return response.json()


def step(client, game_id, action, advice=False):
    return client.post(f"/api/human/{game_id}/step", json={"action": action, "advice": advice})


def test_schema_names_match_the_python_enums():
    assert list(typing.get_args(ActionName)) == [a.name for a in Action]
    assert AGENTS == ["q-learning", "dqn", "shortest-path", "random"]


# ------------------------------------------------------------------ ajan oynatma (4.1–4.3)
@pytest.mark.parametrize("agent", AGENTS)
def test_same_seed_gives_identical_frames(client, agent):
    assert play(client, agent, 7) == play(client, agent, 7)


def test_same_seed_gives_the_same_start_for_every_agent(client):
    """Karar 4.3: aynı seed = aynı başlangıç (sonrası ajanlara göre ayrışabilir)."""
    starts = [play(client, agent, 11)["frames"][0] for agent in AGENTS]
    assert all(start == starts[0] for start in starts)


def test_only_learning_agents_frames_carry_q_values(client):
    for agent in ("q-learning", "dqn"):
        frames = play(client, agent, 3)["frames"][1:]
        assert all(len(f["q_values"]) == 5 and not f["explored"] for f in frames)
    for agent in ("shortest-path", "random"):
        assert all(f["q_values"] == [] for f in play(client, agent, 3)["frames"])


# ------------------------------------------------------------------ rastgele müze (Sprint 6b)
@pytest.mark.parametrize("agent", AGENTS)
def test_random_museum_is_playable_and_repeatable(client, agent):
    reference = {"size": 8, "number": 123_456}
    data = play(client, agent, 5, reference)
    assert data == play(client, agent, 5, reference)
    grid = museum(8, 123_456)
    assert data["museum"] == reference and data["map"]["name"] == grid.name
    assert data["frames"][0]["thief"] == list(grid.start)
    walkable = {tuple(p) for p in grid.walkable_positions()}
    assert all(tuple(f["thief"]) in walkable for f in data["frames"])
    other = play(client, agent, 5, {"size": 8, "number": 123_457})
    assert other["map"]["rows"] != data["map"]["rows"]


def test_own_map_play_carries_no_museum(client):
    data = play(client, "q-learning", 5)
    assert data["museum"] is None and data["map"] is None


@pytest.mark.parametrize("museum_ref", [{"size": 9, "number": 1}, {"size": 8, "number": -1}])
def test_invalid_museum_is_422(client, museum_ref):
    request = {"run": RUN_ID, "agent": "random", "seed": 1, "museum": museum_ref}
    assert client.post("/api/play", json=request).status_code == 422


def test_many_random_museums_are_valid():
    for number in range(2000, 2100):
        for size in (8, 12, 16):
            museum(size, number)  # geçersiz harita MapFormatError fırlatır


def test_dqn_info_and_missing_dqn(client, tmp_path):
    assert client.get("/api/dqn").json()["unseen_success"] == 0.7
    write_run(tmp_path)
    empty = TestClient(create_app(models_dir=tmp_path, web_dir=None))
    assert empty.get("/api/dqn").status_code == 404
    response = empty.post("/api/play", json={"run": RUN_ID, "agent": "dqn", "seed": 1})
    assert response.status_code == 404 and "generalization" in response.json()["detail"]
    assert empty.post(
        "/api/play", json={"run": RUN_ID, "agent": "q-learning", "seed": 1}
    ).is_success


def test_play_matches_a_plain_rollout(client):
    """Kayıtlı oynatma, değerlendirmede kullanılan `run_episode` ile aynı bölümü üretmeli."""
    data = play(client, "shortest-path", 21)
    result = run_episode(StealthEnv(LEVEL, EnvConfig()), ShortestPathAgent(LEVEL), seed=21)
    assert data["outcome"] == result.outcome.value
    assert data["steps"] == result.steps == len(data["frames"]) - 1
    assert data["total_reward"] == pytest.approx(result.total_reward)
    assert data["frames"][-1]["total_reward"] == pytest.approx(result.total_reward)


@pytest.mark.parametrize(
    "body",
    [
        {"run": RUN_ID, "agent": "sarsa", "seed": 1},
        {"run": RUN_ID, "agent": "random", "seed": -1},
        {"run": RUN_ID, "agent": "random", "seed": 2**31},
        {"run": RUN_ID, "agent": "random"},
    ],
)
def test_invalid_play_request_is_422(client, body):
    assert client.post("/api/play", json=body).status_code == 422


@pytest.mark.parametrize("run_id", ["nope", "..", "level_01_seed9"])
def test_play_on_unknown_or_incomplete_run_is_404(client, run_id):
    body = {"run": run_id, "agent": "random", "seed": 1}
    assert client.post("/api/play", json=body).status_code == 404


# ------------------------------------------------------------------ aşamaları karşılaştırma (4e)
def play_stage(client, episode, seed=4):
    request = {"run": RUN_ID, "agent": "q-learning", "seed": seed, "episode": episode}
    return client.post("/api/play", json=request)


@pytest.mark.parametrize(
    ("episodes", "every", "expected"),
    [
        (50_000, 250, [0, 5000, 15000, 50000]),
        (20_000, 250, [0, 2000, 6000, 20000]),
        (60, 20, [0, 20, 60]),
    ],
)
def test_stage_episodes(episodes, every, expected):
    """Karar 4e.2: başlangıç, %10, %30 ve son; kısa eğitimde çakışanlar bir kez."""
    assert stage_episodes(episodes, every) == expected


def test_stage_agent_uses_the_checkpoint_table(models):
    models_dir, files = models
    repo = RunRepository(models_dir)
    agent = repo.stage_agent(repo.get(RUN_ID), 20)
    checkpoint = load_checkpoint(CheckpointStore(20, files.checkpoint_dir).path_for(20))
    assert agent.epsilon == 0.0 and agent.q_table.keys() == checkpoint.q_table.keys()
    assert all((agent.q_table[k] == v).all() for k, v in checkpoint.q_table.items())


def test_stage_play_is_repeatable_and_the_last_stage_is_the_final_table(client):
    first = play_stage(client, 20)
    assert first.status_code == 200 and first.json()["episode"] == 20
    assert first.json() == play_stage(client, 20).json()
    final = play_stage(client, 60).json()
    assert final["frames"] == play(client, "q-learning", 4)["frames"]


@pytest.mark.parametrize("episode", [10, 80, 61])
def test_stage_play_outside_the_checkpoints_is_404(client, episode):
    assert play_stage(client, episode).status_code == 404


@pytest.mark.parametrize(
    "extra", [{"agent": "dqn"}, {"museum": {"size": 8, "number": 1}}, {"episode": -20}]
)
def test_stage_play_only_for_q_learning_on_its_own_map(client, extra):
    request = {"run": RUN_ID, "agent": "q-learning", "seed": 1, "episode": 20} | extra
    assert client.post("/api/play", json=request).status_code == 422


def test_stages_report_each_stage(client, models):
    response = client.get(f"/api/runs/{RUN_ID}/stages")
    assert response.status_code == 200, response.text
    data = response.json()
    assert [s["episode"] for s in data["stages"]] == [0, 20, 60]
    assert [s["final"] for s in data["stages"]] == [False, False, True]
    assert data["episodes"] == 100 and data["seed"] == EVAL_SEED
    final = data["stages"][-1]
    report = evaluate(
        StealthEnv(LEVEL, EnvConfig()), QLearningAgent.load(models[1].model_path, seed=0), 100
    )
    assert final["success_rate"] == report.success_rate
    assert final["treasure_rate"] == report.treasure_rate
    for stage in data["stages"]:
        rates = stage["success_rate"], stage["detection_rate"], stage["timeout_rate"]
        assert sum(rates) == pytest.approx(1.0)


@pytest.mark.parametrize("run_id", ["nope", "level_01_seed9"])
def test_stages_of_unknown_or_incomplete_run_is_404(client, run_id):
    assert client.get(f"/api/runs/{run_id}/stages").status_code == 404


# ------------------------------------------------------------------ insan oyunu (4.4–4.6)
def test_new_game_starts_at_step_zero(client):
    game = new_game(client)
    assert game["frame"]["step"] == 0 and game["frame"]["action"] is None
    assert game["done"] is False and game["outcome"] is None and game["advice"] is None
    assert game["frame"]["thief"] == [LEVEL.start.row, LEVEL.start.col]


def test_human_follows_the_same_rules_as_the_agent(client):
    """Ajanın eylemlerini insan aynı seed ile girerse kareler birebir aynı olmalı (kayma dahil)."""
    agent_play = play(client, "shortest-path", 13)
    game = new_game(client, seed=13)
    frames = [game["frame"]]
    for frame in agent_play["frames"][1:]:
        response = step(client, game["id"], frame["action"])
        assert response.status_code == 200
        frames.append(response.json()["frame"])
    last = response.json()
    assert frames == agent_play["frames"]
    assert last["done"] is True and last["outcome"] == agent_play["outcome"]


def test_move_after_the_game_is_over_is_409(client):
    agent_play = play(client, "shortest-path", 13)
    game = new_game(client, seed=13)
    for frame in agent_play["frames"][1:]:
        step(client, game["id"], frame["action"])
    response = step(client, game["id"], "UP")
    assert response.status_code == 409
    assert "over" in response.json()["detail"]


@pytest.mark.parametrize("action", ["JUMP", "up", 0, None])
def test_invalid_action_is_422(client, action):
    game = new_game(client)
    response = client.post(f"/api/human/{game['id']}/step", json={"action": action})
    assert response.status_code == 422


def test_unknown_game_is_404(client):
    assert step(client, "does-not-exist", "UP").status_code == 404


def test_new_game_on_incomplete_run_is_404(client):
    body = {"run": "level_01_seed9", "seed": 1}
    assert client.post("/api/human", json=body).status_code == 404


def test_oldest_game_is_dropped_when_the_limit_is_reached(models):
    run = RunRepository(models[0]).require_complete(RUN_ID)
    games = HumanGames(max_games=2)
    first, second, third = (games.new(run, seed) for seed in (1, 2, 3))
    with pytest.raises(GameNotFound):
        games.get(first.id)
    assert games.get(second.id) is second and games.get(third.id) is third


# ------------------------------------------------------------------ tavsiye (4.5)
def test_advice_is_the_greedy_action_of_the_trained_agent(client, models):
    _, files = models
    agent = QLearningAgent.load(files.model_path, seed=0)
    game = new_game(client, seed=5, advice=True)
    observation = StealthEnv(LEVEL, EnvConfig()).reset(seed=5)[0]
    values = agent.q_table[encode(observation)]
    data = game["advice"]
    assert data["known"] is True
    assert data["q_values"] == pytest.approx(list(values))
    assert agent.greedy_action(encode(observation)).name in data["best"]
    after = step(client, game["id"], "WAIT", advice=True).json()
    assert after["advice"] is not None
    assert step(client, game["id"], "WAIT").json()["advice"] is None  # istenmedi


def test_advice_for_an_unseen_state_says_unknown():
    observation = StealthEnv(LEVEL, EnvConfig()).reset(seed=0)[0]
    agent = QLearningAgent(seed=0)
    data = advice(agent, observation)
    assert data.known is False and data.q_values == [0.0] * 5
    assert data.best == [a.name for a in Action]  # hepsi eşit
    assert agent.q_table == {}  # tavsiye sormak tabloyu değiştirmez


def test_no_advice_once_the_game_is_over(client):
    agent_play = play(client, "shortest-path", 13)
    game = new_game(client, seed=13)
    for frame in agent_play["frames"][1:]:
        last = step(client, game["id"], frame["action"], advice=True).json()
    assert last["done"] is True and last["advice"] is None


# ------------------------------------------------------------------ değerlendirme
def test_missing_evaluation_is_404_with_the_command(client):
    response = client.get(f"/api/runs/{RUN_ID}/evaluation")
    assert response.status_code == 404
    assert f"--run {RUN_ID}" in response.json()["detail"]


def test_saved_evaluation_is_served(tmp_path):
    files, _ = write_run(tmp_path)
    env = StealthEnv(LEVEL, EnvConfig())
    reports = [evaluate(env, ShortestPathAgent(LEVEL), episodes=5, seed=100)]
    files.save_evaluation(reports, seed=100)
    client = TestClient(create_app(models_dir=tmp_path, web_dir=None))
    data = client.get(f"/api/runs/{RUN_ID}/evaluation").json()
    assert data["seed"] == 100
    row = data["reports"][0]
    assert row["agent"] == "shortest-path" and row["episodes"] == 5
    assert row["success_rate"] == reports[0].success_rate
