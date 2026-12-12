"""`models/` altındaki eğitim klasörlerini arayüze sunar.

Bu modül HTTP bilmez: yalnızca eğitim dosyalarını okur ve `protocol` şemalarına çevirir.
Böylece aynı mantık `TestClient` olmadan da test edilebilir.
"""

import math
import re
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

from shadow_heist.agents.q_learning_agent import QLearningAgent
from shadow_heist.env.actions import Action
from shadow_heist.env.grid_map import GridMap, Tile, load_level
from shadow_heist.env.stealth_env import StealthEnv
from shadow_heist.server.protocol import (
    AgentMaps,
    EvaluationRow,
    EvaluationView,
    FrameView,
    GuardState,
    HistoryView,
    MapView,
    PhaseMap,
    RunDetail,
    RunSummary,
    StageRow,
    StagesView,
)
from shadow_heist.training.checkpoints import CheckpointStore, load_checkpoint
from shadow_heist.training.episode_log import load_history
from shadow_heist.training.evaluator import EVAL_SEED, evaluate
from shadow_heist.training.recorder import Frame
from shadow_heist.training.replay import replay_episode
from shadow_heist.training.run_files import RunFiles, RunInfo
from shadow_heist.training.trainer import EpisodeRecord
from shadow_heist.training.value_map import cell_counts, policy_map, value_map

# Klasör adı yalnızca bu karakterlerden oluşabilir; "../" gibi yollar baştan reddedilir.
_RUN_ID = re.compile(r"^[A-Za-z0-9_\-]+$")
ACTION_NAMES = [a.name for a in Action]
STAGE_FRACTIONS = (0.0, 0.1, 0.3)  # Karar 4e.2: başlangıç, %10, %30 (son aşama eğitimin sonu)
STAGE_EPISODES = 100  # Karar 4e.4: aşama başına test bölümü


class RunNotFound(LookupError):
    """İstenen eğitim klasörü yok (ya da adı geçersiz)."""


class EpisodeNotFound(LookupError):
    """İstenen bölüm eğitim aralığının dışında ya da eğitim yarım kaldığı için kaydedilmemiş."""


class RunIncomplete(LookupError):
    """Eğitim yarım kalmış: q_final.npz veya history.csv yok."""


class EvaluationMissing(LookupError):
    """Eğitim klasöründe evaluation.json yok (Sprint 4a-2'den önce eğitilmiş olabilir)."""


@dataclass(frozen=True)
class Run:
    id: str
    files: RunFiles
    info: RunInfo
    grid: GridMap

    @property
    def complete(self) -> bool:
        return self.files.model_path.exists() and self.files.history_path.exists()

    def summary(self) -> RunSummary:
        return RunSummary(
            id=self.id,
            level=self.info.level,
            guard_enabled=self.info.guard_enabled,
            seed=self.info.train.seed,
            episodes=self.info.train.episodes,
            checkpoint_every=self.info.checkpoint_every,
            complete=self.complete,
            stopped_at=self.info.stopped_at,
        )


# ------------------------------------------------------------------ dönüştürücüler
def _cell(pos) -> tuple[int, int]:
    return (int(pos.row), int(pos.col))


def map_view(grid: GridMap) -> MapView:
    symbol = {Tile.WALL: "#", Tile.FLOOR: ".", Tile.SHADOW: "~"}
    return MapView(
        name=grid.name,
        width=grid.width,
        height=grid.height,
        rows=["".join(symbol[t] for t in row) for row in grid.tiles],
        start=_cell(grid.start),
        treasure=_cell(grid.treasure),
        guard_start=_cell(grid.guard_start) if grid.guard_start else None,
        waypoints=[_cell(p) for p in grid.waypoints],
    )


def frame_view(frame: Frame) -> FrameView:
    guard = None
    if frame.guard is not None:
        guard = GuardState(
            position=_cell(frame.guard.position),
            facing=frame.guard.facing.name,
            mode=frame.guard.mode.name,
            suspicion=frame.guard.suspicion,
        )
    return FrameView(
        step=frame.step,
        thief=_cell(frame.thief),
        has_item=frame.has_item,
        guard=guard,
        vision=[_cell(p) for p in frame.vision],
        action=frame.action.name if frame.action is not None else None,
        executed_action=frame.executed_action.name if frame.executed_action is not None else None,
        explored=frame.explored,
        q_values=list(frame.q_values),
        reward=frame.reward,
        total_reward=frame.total_reward,
        slipped=frame.slipped,
        spotted=frame.spotted,
        heard=frame.heard,
    )


def _phase_map(agent: QLearningAgent, grid: GridMap, has_item: bool) -> PhaseMap:
    values = value_map(agent, grid, has_item)
    policy = policy_map(agent, grid, has_item)
    visits, states = cell_counts(agent, grid, has_item)
    return PhaseMap(
        # JSON'da NaN yoktur; bilinmeyen hücreler None (null) olarak gider.
        value=[[None if math.isnan(v) else round(float(v), 3) for v in row] for row in values],
        policy=[[None if a < 0 else ACTION_NAMES[a] for a in row] for row in policy],
        visits=visits.tolist(),
        states=states.tolist(),
    )


def agent_maps(agent: QLearningAgent, grid: GridMap) -> AgentMaps:
    return AgentMaps(before=_phase_map(agent, grid, False), after=_phase_map(agent, grid, True))


def history_view(history: list[EpisodeRecord]) -> HistoryView:
    return HistoryView(
        outcome=[r.outcome.value for r in history],
        total_reward=[r.total_reward for r in history],
        steps=[r.steps for r in history],
        epsilon=[r.epsilon for r in history],
        picked_item=[r.picked_item for r in history],
    )


# ------------------------------------------------------------------ depo
def stage_episodes(episodes: int, every: int) -> list[int]:
    """Karşılaştırılacak aşamalar (karar 4e.2): kontrol noktası aralığına yuvarlanır.

    50.000 bölüm, 250 aralık → [0, 5000, 15000, 50000]. Kısa eğitimde çakışanlar bir kez yer alır.
    """
    points = [round(episodes * f / every) * every for f in STAGE_FRACTIONS]
    return sorted({p for p in points if p < episodes} | {episodes})


class RunRepository:
    def __init__(self, models_dir: Path) -> None:
        self.models_dir = models_dir
        self._stages: dict[tuple[str, int], StagesView] = {}

    def list_runs(self) -> list[Run]:
        if not self.models_dir.is_dir():
            return []
        runs = []
        for directory in sorted(self.models_dir.iterdir()):
            if directory.is_dir() and (directory / "run.json").exists():
                try:
                    runs.append(self.get(directory.name))
                except (RunNotFound, ValueError, KeyError, OSError):
                    continue  # Bozuk run.json veya eksik harita: listede gösterilmez
        return runs

    def get(self, run_id: str) -> Run:
        if not _RUN_ID.match(run_id):
            raise RunNotFound(run_id)
        files = RunFiles(self.models_dir / run_id)
        if not files.info_path.exists():
            raise RunNotFound(run_id)
        info = files.load_info()
        try:
            grid = load_level(info.level)
        except FileNotFoundError as error:
            raise RunNotFound(run_id) from error
        return Run(run_id, files, info, grid)

    def detail(self, run_id: str) -> RunDetail:
        run = self.get(run_id)
        return RunDetail(
            run=run.summary(),
            map=map_view(run.grid),
            alarm_threshold=run.info.env_config.guard.alarm_threshold,
        )

    def history(self, run_id: str) -> list[EpisodeRecord]:
        run = self.require_complete(run_id)
        path = run.files.history_path
        return _cached_history(str(path), path.stat().st_mtime_ns)

    def final_maps(self, run_id: str) -> AgentMaps:
        run = self.require_complete(run_id)
        agent = QLearningAgent.load(run.files.model_path)
        return agent_maps(agent, run.grid)

    def episode(
        self, run_id: str, episode: int
    ) -> tuple[EpisodeRecord, list[FrameView], AgentMaps]:
        """Bölüm N'i kontrol noktasından yeniden üretir.

        Isı haritası, bölüm başlamadan hemen önceki Q-tablosundan hesaplanır (karar 3.6).
        """
        run = self.require_complete(run_id)
        if not 0 <= episode < run.info.episodes_done:
            raise EpisodeNotFound(episode)
        store = CheckpointStore(run.info.checkpoint_every, run.files.checkpoint_dir)
        captured: list[AgentMaps] = []
        recorded = replay_episode(
            run.grid,
            run.info.env_config,
            run.info.train,
            store,
            episode,
            before_record=lambda agent: captured.append(agent_maps(agent, run.grid)),
        )
        return recorded.record, [frame_view(f) for f in recorded.frames], captured[0]

    def stage_agent(self, run: Run, episode: int, seed: int | None = None) -> QLearningAgent:
        """Bölüm `episode` başlamadan önceki Q-tablosuyla, keşfi kapalı ajan.

        `episode` eğitimin sonuysa son tablo (`q_final.npz`), değilse o bölümün kontrol noktası.
        """
        done, every = run.info.episodes_done, run.info.checkpoint_every
        if episode == done:
            return QLearningAgent.load(run.files.model_path, seed=seed)
        if not 0 <= episode < done or episode % every:
            raise EpisodeNotFound(episode)
        store = CheckpointStore(every, run.files.checkpoint_dir)
        checkpoint = load_checkpoint(store.path_for(episode))
        agent = QLearningAgent(run.info.train.alpha, run.info.train.gamma, epsilon=0.0, seed=seed)
        agent.q_table = {state: values.copy() for state, values in checkpoint.q_table.items()}
        return agent

    def stages(self, run_id: str) -> StagesView:
        """Her aşamada 100 keşifsiz test bölümü (karar 4e.4); eğitim değişene kadar saklanır."""
        run = self.require_complete(run_id)
        key = (run_id, run.files.model_path.stat().st_mtime_ns)
        if key not in self._stages:
            rows = []
            for episode in stage_episodes(run.info.episodes_done, run.info.checkpoint_every):
                env = StealthEnv(run.grid, run.info.env_config)
                # Ajanın üreteci de sabit: eşitlikte seçim hep aynı olsun (evaluate gibi).
                report = evaluate(env, self.stage_agent(run, episode, seed=0), STAGE_EPISODES)
                rows.append(
                    StageRow(
                        episode=episode,
                        final=episode == run.info.episodes_done,
                        success_rate=report.success_rate,
                        treasure_rate=report.treasure_rate,
                        detection_rate=report.detection_rate,
                        timeout_rate=report.timeout_rate,
                    )
                )
            self._stages[key] = StagesView(episodes=STAGE_EPISODES, seed=EVAL_SEED, stages=rows)
        return self._stages[key]

    def evaluation(self, run_id: str) -> EvaluationView:
        run = self.require_complete(run_id)
        if not run.files.evaluation_path.exists():
            raise EvaluationMissing(run_id)
        reports, seed = run.files.load_evaluation()
        return EvaluationView(seed=seed, reports=[EvaluationRow(**asdict(r)) for r in reports])

    def require_complete(self, run_id: str) -> Run:
        """Eğitimi döndürür; q_final.npz veya history.csv yoksa RunIncomplete fırlatır."""
        run = self.get(run_id)
        if not run.complete:
            raise RunIncomplete(run_id)
        return run


@lru_cache(maxsize=8)
def _cached_history(path: str, _mtime_ns: int) -> list[EpisodeRecord]:
    """Dosya değişmedikçe (değişiklik zamanı aynı kaldıkça) CSV yeniden okunmaz."""
    return load_history(Path(path))
