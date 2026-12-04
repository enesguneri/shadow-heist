"""Canlı eğitim: tarayıcıdan başlatıp öğrenirken izlemek (Sprint 4a-3, kararlar 2.1–2.6, 8.2).

Eğitim arka planda ayrı bir iş parçacığında (thread) koşar ve `train` komutuyla **aynı adımları
aynı sırayla** yapar: kontrol noktası → bölüm → özet. Bu yüzden aynı seed ile aynı Q-tablosu çıkar.

Tarayıcıyla iletişim tek yönlü bir "anlık durum" üzerinden yürür: eğitim iş parçacığı her bölümden
sonra durumu (ilerleme, son 200 bölüm, grafik noktaları, örnek bölüm, ısı haritası) kilit altında
günceller; WebSocket ve REST uç noktaları yalnızca bu durumu okur. Eğitim tarayıcıyı hiç beklemez;
tek istisna *Watch every episode* modudur (orada eğitim, bölümün oynatılmasının bitmesini bekler).

Isı haritası da eğitim iş parçacığında hesaplanır: Q-tablosu (bir sözlük) eğitim sürerken değiştiği
için başka bir iş parçacığından okunması güvenli olmazdı. Saniyede en fazla bir kez hesaplanır.

GIL notu: Python'da aynı anda yalnızca bir iş parçacığı Python kodu çalıştırır. Sunucu istekleri
cevaplarken eğitim kısa süre bekler; bu etkinin büyüklüğü sprint günlüğünde ölçülmüştür.
"""

import shutil
import threading
import time
from collections import deque
from dataclasses import asdict
from pathlib import Path

from shadow_heist.agents.random_agent import RandomAgent
from shadow_heist.agents.shortest_path_agent import ShortestPathAgent
from shadow_heist.config import EnvConfig, TrainConfig
from shadow_heist.env.grid_map import MAPS_DIR, load_level
from shadow_heist.env.stealth_env import Outcome
from shadow_heist.server.protocol import (
    AgentMaps,
    EvaluationRow,
    LevelView,
    LivePoint,
    LiveRequest,
    LiveSample,
    LiveStatus,
    LiveTarget,
    LiveWindow,
)
from shadow_heist.server.runs import ACTION_NAMES, agent_maps, frame_view, map_view
from shadow_heist.training.checkpoints import CheckpointStore
from shadow_heist.training.episode_log import save_history
from shadow_heist.training.evaluator import EVAL_SEED, evaluate
from shadow_heist.training.recorder import RecordedEpisode, record_episode
from shadow_heist.training.run_files import RunFiles, RunInfo, run_id_for
from shadow_heist.training.trainer import EpisodeRecord, epsilon_at, make_run, run_training_episode

WINDOW = 200  # Grafikler son bu kadar bölümü özetler (karar 2.5)
CHART_POINTS = 500  # Bir eğitimin grafiğinde en fazla bu kadar nokta
MAPS_INTERVAL = 1.0  # Isı haritası en fazla saniyede bir
DEFAULT_EPISODES = {"level_01": 20_000, "level_02": 50_000}  # Sprint 3a'daki eğitimlerle aynı
ACTIVE = ("running", "paused", "evaluating")


class TrainingBusy(RuntimeError):
    """Aynı anda yalnızca bir eğitim koşabilir."""


class RunExists(RuntimeError):
    """Hedef klasörde zaten bir eğitim var ve üzerine yazma onaylanmadı."""


class NoTraining(LookupError):
    """Kontrol edilecek bir eğitim yok."""


class UnknownLevel(LookupError):
    """`maps/` klasöründe böyle bir harita yok."""


class WrongState(RuntimeError):
    """İstenen işlem eğitimin şu anki durumunda yapılamaz (ör. bitmiş eğitimi duraklatmak)."""


def level_names() -> list[str]:
    return sorted(path.stem for path in MAPS_DIR.glob("*.txt"))


def level_views() -> list[LevelView]:
    return [
        LevelView(
            map=map_view(load_level(name)), default_episodes=DEFAULT_EPISODES.get(name, 20_000)
        )
        for name in level_names()
    ]


class LiveTraining:
    """Tek bir canlı eğitim. Kontrol metotları (pause, stop…) sunucu thread'lerinden çağrılır."""

    def __init__(
        self, request: LiveRequest, files: RunFiles, checkpoint_every: int, eval_episodes: int
    ) -> None:
        self.request = request
        self.files = files
        self.run_id = files.directory.name
        self.grid = load_level(request.level)
        self.env_config = EnvConfig(guard_enabled=request.guard_enabled)
        self.config = TrainConfig(episodes=request.episodes, seed=request.seed)
        self.checkpoint_every = checkpoint_every
        self.eval_episodes = eval_episodes

        self._lock = threading.Lock()
        self._resume = threading.Event()  # Temizlenince eğitim bir sonraki bölümden önce bekler
        self._resume.set()
        self._advance = threading.Event()  # Watch modunda "bölüm oynatıldı, devam et"
        self._stop = False

        self.state = "running"
        self.speed = request.speed
        self.sample_every = request.sample_every
        self.done = 0
        self.epsilon = epsilon_at(0, self.config)
        self.waiting = False
        self.error: str | None = None
        self.evaluating_agent: str | None = None
        self.evaluation: list[EvaluationRow] | None = None
        self._window: deque[EpisodeRecord] = deque(maxlen=WINDOW)
        self.points: list[LivePoint] = []
        self._point_every = max(1, request.episodes // CHART_POINTS)
        self._sample: LiveSample | None = None
        self._maps: AgentMaps | None = None
        self._maps_version = 0
        self._maps_episode = 0
        self._maps_time = float("-inf")
        self._elapsed_before = 0.0  # Duraklatmalardan önce birikmiş süre
        self._active_since: float | None = None
        self._thread = threading.Thread(target=self._run, name=f"live-{self.run_id}", daemon=True)

    # ------------------------------------------------------------------ kontrol
    def start(self) -> None:
        # run.json hemen yazılır: eğitim, bitene kadar listede "incomplete" görünür.
        self.files.save_info(self._info())
        self._active_since = time.perf_counter()
        self._thread.start()

    @property
    def active(self) -> bool:
        return self.state in ACTIVE

    def pause(self) -> None:
        with self._lock:
            if self.state != "running":
                raise WrongState(f"Only a running training can be paused (it is {self.state}).")
            self._freeze_clock()
            self.state = "paused"
            self._resume.clear()

    def resume(self) -> None:
        with self._lock:
            if self.state != "paused":
                raise WrongState(f"Only a paused training can be resumed (it is {self.state}).")
            self._active_since = time.perf_counter()
            self.state = "running"
            self._resume.set()

    def stop(self) -> None:
        """Karar 2.3: o ana kadarki eğitim kaydedilir, `run.json`'da yarım kaldığı işaretlenir."""
        with self._lock:
            if self.state not in ("running", "paused"):
                raise WrongState(f"Only a running or paused training can stop ({self.state}).")
            self._stop = True
            self._resume.set()
            self._advance.set()

    def set_speed(self, speed: str, sample_every: int) -> None:
        with self._lock:
            if not self.active:
                raise WrongState(f"The training is {self.state}; its speed can no longer change.")
            self.speed = speed
            self.sample_every = sample_every

    def advance(self, episode: int) -> None:
        """Watch modu: tarayıcı `episode` bölümünü oynatmayı bitirdi, eğitim devam edebilir."""
        with self._lock:
            if self._sample is not None and self._sample.episode == episode:
                self._advance.set()  # Eski bir bölüm için gelen geç istek yeni bölümü atlatmasın

    def join(self, timeout: float | None = None) -> None:
        self._thread.join(timeout)

    # ------------------------------------------------------------------ okuma
    def status(self) -> LiveStatus:
        with self._lock:
            elapsed = self._elapsed()
            window = self._window_stats()
            return LiveStatus(
                state=self.state,
                run_id=self.run_id,
                level=self.request.level,
                guard_enabled=self.request.guard_enabled,
                seed=self.request.seed,
                episodes=self.config.episodes,
                done=self.done,
                alarm_threshold=self.env_config.guard.alarm_threshold,
                epsilon=self.epsilon,
                speed=self.speed,
                sample_every=self.sample_every,
                episodes_per_second=self.done / elapsed if elapsed > 0 else 0.0,
                elapsed=elapsed,
                window=window,
                latest_sample=self._sample.episode if self._sample else None,
                waiting_for_viewer=self.waiting,
                maps_version=self._maps_version,
                evaluating_agent=self.evaluating_agent,
                evaluation=self.evaluation,
                error=self.error,
            )

    def points_since(self, index: int) -> list[LivePoint]:
        with self._lock:
            return self.points[index:]

    def sample(self) -> LiveSample | None:
        with self._lock:
            return self._sample

    def maps(self) -> tuple[int, int, AgentMaps | None]:
        with self._lock:
            return self._maps_version, self._maps_episode, self._maps

    # ------------------------------------------------------------------ eğitim iş parçacığı
    def _run(self) -> None:
        try:
            self._train()
        except Exception as error:  # noqa: BLE001 — beklenmeyen hata arayüzde gösterilir
            with self._lock:
                self._freeze_clock()
                self.state = "failed"
                self.error = f"{type(error).__name__}: {error}"

    def _train(self) -> None:
        env, agent = make_run(self.grid, self.env_config, self.config)
        store = CheckpointStore(self.checkpoint_every, self.files.checkpoint_dir)
        history: list[EpisodeRecord] = []
        # `trainer.train` ile aynı sıra: kontrol noktası → bölüm → özet.
        for episode in range(self.config.episodes):
            self._resume.wait()  # Duraklatıldıysa burada bekler
            if self._stop:
                break
            store.maybe_save(episode, agent, env)
            recorded: RecordedEpisode | None = None
            if self._records(episode):
                self._advance.clear()
                recorded = record_episode(env, agent, episode, self.config)
                record = recorded.record
            else:
                record = run_training_episode(env, agent, episode, self.config)
            history.append(record)
            self._after_episode(record, agent)
            if recorded is not None:
                self._publish(recorded)
                if self.speed == "watch":
                    self._wait_for_viewer()

        self._update_maps(agent)
        agent.save(self.files.model_path)
        save_history(self.files.history_path, history)
        with self._lock:
            self._freeze_clock()
        if len(history) < self.config.episodes:
            self.files.save_info(self._info(stopped_at=len(history)))
            with self._lock:
                self.state = "stopped"
            return

        # Karar 2.6: eğitim sonunda keşifsiz değerlendirme (train komutundakiyle aynı üç ajan).
        with self._lock:
            self.state = "evaluating"
        reports = []
        for candidate in (agent, ShortestPathAgent(self.grid), RandomAgent(seed=self.config.seed)):
            with self._lock:
                self.evaluating_agent = candidate.name
            reports.append(evaluate(env, candidate, episodes=self.eval_episodes))
        self.files.save_evaluation(reports, seed=EVAL_SEED)
        with self._lock:
            self.evaluating_agent = None
            self.evaluation = [EvaluationRow(**asdict(r)) for r in reports]
            self.state = "finished"

    def _records(self, episode: int) -> bool:
        """Bu bölüm adım adım kaydedilip tarayıcıya örnek olarak verilecek mi? (karar 2.1)"""
        if self.speed == "watch":
            return True
        if self.speed == "sample":
            return episode % self.sample_every == 0
        return False

    def _after_episode(self, record: EpisodeRecord, agent) -> None:
        with self._lock:
            self.done = record.episode + 1
            self.epsilon = record.epsilon
            self._window.append(record)
            if self.done % self._point_every == 0 or self.done == self.config.episodes:
                w = self._window_stats()
                self.points.append(
                    LivePoint(
                        episode=self.done,
                        escaped=w.escaped,
                        detected=w.detected,
                        timeout=w.timeout,
                        mean_return=w.mean_return,
                    )
                )
        if time.perf_counter() - self._maps_time >= MAPS_INTERVAL:
            self._update_maps(agent)

    def _update_maps(self, agent) -> None:
        maps = agent_maps(agent, self.grid)  # Eğitim iş parçacığında: tablo bu sırada değişmez
        with self._lock:
            self._maps = maps
            self._maps_version += 1
            self._maps_episode = self.done
            self._maps_time = time.perf_counter()

    def _publish(self, recorded: RecordedEpisode) -> None:
        record = recorded.record
        sample = LiveSample(
            episode=record.episode,
            outcome=record.outcome.value,
            total_reward=record.total_reward,
            steps=record.steps,
            epsilon=record.epsilon,
            actions=ACTION_NAMES,
            frames=[frame_view(f) for f in recorded.frames],
        )
        with self._lock:
            self._sample = sample

    def _wait_for_viewer(self) -> None:
        """Watch modu: tarayıcı bölümü oynatıp bitirene (ya da mod değişene) kadar bekle."""
        with self._lock:
            self.waiting = True
        while not self._stop and self.speed == "watch":
            if self._advance.wait(0.1):
                break
        with self._lock:
            self.waiting = False

    # ------------------------------------------------------------------ yardımcılar (kilit altında)
    def _window_stats(self) -> LiveWindow:
        n = len(self._window)
        if n == 0:
            return LiveWindow(size=0, escaped=0.0, detected=0.0, timeout=0.0, mean_return=0.0)
        outcomes = [r.outcome for r in self._window]
        return LiveWindow(
            size=n,
            escaped=outcomes.count(Outcome.ESCAPED) / n,
            detected=(outcomes.count(Outcome.DETECTED) + outcomes.count(Outcome.CAUGHT)) / n,
            timeout=outcomes.count(Outcome.TIMEOUT) / n,
            mean_return=sum(r.total_reward for r in self._window) / n,
        )

    def _elapsed(self) -> float:
        running = time.perf_counter() - self._active_since if self._active_since else 0.0
        return self._elapsed_before + running

    def _freeze_clock(self) -> None:
        self._elapsed_before = self._elapsed()
        self._active_since = None

    def _info(self, stopped_at: int | None = None) -> RunInfo:
        return RunInfo(
            self.request.level,
            self.request.guard_enabled,
            self.config,
            self.checkpoint_every,
            stopped_at=stopped_at,
        )


class LiveManager:
    """Sunucudaki tek canlı eğitimi tutar (karar 2 varsayımı: aynı anda tek eğitim)."""

    def __init__(self, models_dir: Path, checkpoint_every: int, eval_episodes: int) -> None:
        self.models_dir = models_dir
        self.checkpoint_every = checkpoint_every
        self.eval_episodes = eval_episodes
        self.current: LiveTraining | None = None
        self._lock = threading.Lock()

    def files_for(self, level: str, seed: int, guard_enabled: bool) -> RunFiles:
        if level not in level_names():
            raise UnknownLevel(level)
        return RunFiles(self.models_dir / run_id_for(level, seed, guard_enabled))

    def target(self, level: str, seed: int, guard_enabled: bool) -> LiveTarget:
        files = self.files_for(level, seed, guard_enabled)
        info = files.load_info() if files.info_path.exists() else None
        return LiveTarget(
            run_id=files.directory.name,
            exists=files.directory.exists(),
            episodes=info.train.episodes if info else None,
            stopped_at=info.stopped_at if info else None,
        )

    def start(self, request: LiveRequest) -> LiveTraining:
        with self._lock:
            if self.current is not None and self.current.active:
                raise TrainingBusy(self.current.run_id)
            files = self.files_for(request.level, request.seed, request.guard_enabled)
            if files.directory.exists():
                if not request.overwrite:
                    raise RunExists(files.directory.name)
                # Ekran 8c'de onaylandı: eski Q-tablosu, özetler ve kontrol noktaları silinir.
                shutil.rmtree(files.directory)
            training = LiveTraining(request, files, self.checkpoint_every, self.eval_episodes)
            training.start()
            self.current = training
            return training

    def require(self) -> LiveTraining:
        if self.current is None:
            raise NoTraining()
        return self.current
