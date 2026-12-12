"""FastAPI uygulaması: REST uç noktaları ve `web/` klasörünün statik sunumu.

Uç noktalar (Sprint 4a-1):
    GET /api/health                            bağlantı yoklaması
    GET /api/runs                              eğitim listesi
    GET /api/runs/{run}                        eğitim bilgisi + harita
    GET /api/runs/{run}/history                tüm bölüm özetleri (sütun sütun)
    GET /api/runs/{run}/value-map              son Q-tablosundan ısı ve politika haritası
    GET /api/runs/{run}/episodes/{n}           bölüm N: kareler + o anki ısı/politika haritası

Uç noktalar (Sprint 4a-2):
    GET  /api/runs/{run}/evaluation            eğitim sonundaki değerlendirme (evaluation.json)
    POST /api/play                             ajan + seed → keşifsiz bir bölümün kareleri
    GET  /api/dqn                              kayıtlı DQN'in başarısı (Sprint 6b)
    POST /api/human                            yeni insan oyunu → başlangıç karesi
    POST /api/human/{id}/step                  insanın hamlesi → yeni kare (+ istenirse tavsiye)

Uç noktalar (Sprint 4a-3, canlı eğitim):
    GET  /api/levels                           haritalar (başlatma formu ve önizleme)
    GET  /api/training/target                  eğitim hangi klasöre yazılacak, orada eğitim var mı
    GET  /api/training                         canlı eğitimin durumu (yoksa null)
    POST /api/training                         eğitimi başlat (klasör varsa overwrite onayı gerekir)
    POST /api/training/pause | resume | stop   kontroller (karar 2.3)
    PUT  /api/training/speed                   hız modu (karar 2.1)
    POST /api/training/advance                 Watch modu: tarayıcı bölümü oynatmayı bitirdi
    GET  /api/training/sample                  en yeni örnek bölümün kareleri
    WS   /ws/training                          ilerleme, grafik, ısı haritası (sunucu iter)

Yeniden simülasyon birkaç saniye sürebilen, CPU'yu kullanan bir iştir. Bu yüzden uç noktalar
`async def` değil düz `def` olarak tanımlandı: FastAPI onları ayrı bir iş parçacığında çalıştırır ve
sunucu bu sırada başka istekleri (ör. bölüm listesi) cevaplamaya devam eder.
"""

import asyncio
import zipfile
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from starlette.responses import Response
from starlette.types import Scope

from shadow_heist.env.actions import Action
from shadow_heist.server.live_training import (
    LiveManager,
    LiveTraining,
    NoTraining,
    RunExists,
    TrainingBusy,
    UnknownLevel,
    WrongState,
    level_views,
)
from shadow_heist.server.protocol import (
    AgentMaps,
    DqnInfo,
    EpisodeView,
    EvaluationView,
    HistoryView,
    HumanNewRequest,
    HumanStepRequest,
    HumanView,
    LevelView,
    LiveMapsMessage,
    LiveProgressMessage,
    LiveRequest,
    LiveSample,
    LiveSnapshotMessage,
    LiveStatus,
    LiveTarget,
    PlayRequest,
    PlayView,
    RunDetail,
    RunSummary,
    SpeedRequest,
    StagesView,
)
from shadow_heist.server.runs import (
    ACTION_NAMES,
    EpisodeNotFound,
    EvaluationMissing,
    RunIncomplete,
    RunNotFound,
    RunRepository,
    frame_view,
    history_view,
    map_view,
)
from shadow_heist.server.sessions import (
    DqnMissing,
    GameNotFound,
    GameOver,
    HumanGame,
    HumanGames,
    play,
)
from shadow_heist.training.checkpoints import DEFAULT_EVERY
from shadow_heist.training.generalization import museum
from shadow_heist.training.run_files import DQN_INFO, DQN_WEIGHTS, MODELS_DIR

WEB_DIR = MODELS_DIR.parent / "web"


LIVE_POLL_SECONDS = 0.25  # WebSocket'in durumu okuyup gönderme aralığı


class WebFiles(StaticFiles):
    """`web/` dosyaları, tarayıcının her seferinde "değişti mi?" diye sormasıyla.

    Bu başlık olmadan tarayıcı, dosyanın ne kadar süre geçerli olduğunu kendisi tahmin eder ve
    güncellenen arayüz yerine saatlerce eskisini gösterebilir. "no-cache" saklamayı yasaklamaz:
    dosya değişmediyse sunucu 304 döner ve saklanan kopya kullanılır.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


def create_app(
    models_dir: Path = MODELS_DIR,
    web_dir: Path | None = WEB_DIR,
    checkpoint_every: int = DEFAULT_EVERY,
    eval_episodes: int = 1000,
) -> FastAPI:
    """Testler kendi geçici `models` klasörünü verebilsin diye uygulama bir fabrika ile kurulur."""
    app = FastAPI(title="Shadow Heist", docs_url="/api/docs", redoc_url=None)
    repo = RunRepository(models_dir)
    games = HumanGames()
    live = LiveManager(models_dir, checkpoint_every, eval_episodes)

    def not_found(error: LookupError) -> HTTPException:
        messages = {
            RunNotFound: f"Training run '{error}' was not found in models/.",
            RunIncomplete: f"Training run '{error}' is incomplete (no q_final.npz or history.csv).",
            EpisodeNotFound: f"Episode {error} is outside this training run.",
            EvaluationMissing: (
                f"No evaluation is saved for '{error}'. Create it with: "
                f"python -m shadow_heist.cli.evaluate --run {error}"
            ),
            DqnMissing: (
                "The DQN agent has not been trained yet. Train it with: "
                "python -m shadow_heist.cli.experiments run generalization"
            ),
            GameNotFound: "This game no longer exists on the server. Start a new one.",
        }
        return HTTPException(status_code=404, detail=messages[type(error)])

    @app.get("/api/health")
    def health() -> dict[str, str]:
        """Tarayıcı bağlantının kopup kopmadığını bununla yoklar (karar 6.4)."""
        return {"status": "ok"}

    @app.get("/api/runs")
    def list_runs() -> list[RunSummary]:
        return [run.summary() for run in repo.list_runs()]

    @app.get("/api/runs/{run_id}")
    def run_detail(run_id: str) -> RunDetail:
        try:
            return repo.detail(run_id)
        except RunNotFound as error:
            raise not_found(error) from error

    @app.get("/api/runs/{run_id}/history")
    def run_history(run_id: str) -> HistoryView:
        try:
            return history_view(repo.history(run_id))
        except (RunNotFound, RunIncomplete) as error:
            raise not_found(error) from error

    @app.get("/api/runs/{run_id}/value-map")
    def run_value_map(run_id: str) -> AgentMaps:
        try:
            return repo.final_maps(run_id)
        except (RunNotFound, RunIncomplete) as error:
            raise not_found(error) from error

    @app.get("/api/runs/{run_id}/episodes/{episode}")
    def run_episode(run_id: str, episode: int) -> EpisodeView:
        try:
            record, frames, maps = repo.episode(run_id, episode)
        except (RunNotFound, RunIncomplete, EpisodeNotFound) as error:
            raise not_found(error) from error
        except (OSError, zipfile.BadZipFile) as error:
            # Kontrol noktası dosyası silinmiş ya da bozulmuş: bölüm yeniden üretilemez (ekran 8d).
            raise HTTPException(
                status_code=500,
                detail=f"The checkpoint needed for episode {episode} is missing or unreadable.",
            ) from error
        return EpisodeView(
            episode=record.episode,
            outcome=record.outcome.value,
            total_reward=record.total_reward,
            steps=record.steps,
            epsilon=record.epsilon,
            picked_item=record.picked_item,
            actions=ACTION_NAMES,
            frames=frames,
            maps=maps,
        )

    @app.get("/api/runs/{run_id}/stages")
    def run_stages(run_id: str) -> StagesView:
        """Compare stages (Sprint 4e): eğitimin dört anındaki ajanın test sonuçları."""
        try:
            return repo.stages(run_id)
        except (RunNotFound, RunIncomplete) as error:
            raise not_found(error) from error
        except (OSError, zipfile.BadZipFile) as error:
            raise HTTPException(
                status_code=500,
                detail="A checkpoint needed for the stages is missing or unreadable.",
            ) from error

    @app.get("/api/runs/{run_id}/evaluation")
    def run_evaluation(run_id: str) -> EvaluationView:
        try:
            return repo.evaluation(run_id)
        except (RunNotFound, RunIncomplete, EvaluationMissing) as error:
            raise not_found(error) from error

    @app.post("/api/play")
    def play_episode(request: PlayRequest) -> PlayView:
        """Trained agent modu (kararlar 4.1–4.3): aynı istek her zaman aynı bölümü verir."""
        try:
            run = repo.require_complete(request.run)
        except (RunNotFound, RunIncomplete) as error:
            raise not_found(error) from error
        museum_map = museum(request.museum.size, request.museum.number) if request.museum else None
        try:
            stage = (
                None
                if request.episode is None
                else repo.stage_agent(run, request.episode, request.seed)
            )
            result = play(
                run, request.agent, request.seed, models_dir / DQN_WEIGHTS, museum_map, stage
            )
        except (DqnMissing, EpisodeNotFound) as error:
            raise not_found(error) from error
        except (OSError, zipfile.BadZipFile) as error:
            raise HTTPException(
                status_code=500,
                detail=f"The checkpoint for episode {request.episode} is missing or unreadable.",
            ) from error
        return PlayView(
            run=run.id,
            agent=request.agent,
            seed=request.seed,
            outcome=result.outcome.value,
            total_reward=result.total_reward,
            steps=result.steps,
            picked_item=result.picked_item,
            actions=ACTION_NAMES,
            frames=[frame_view(f) for f in result.frames],
            museum=request.museum,
            map=map_view(museum_map) if museum_map else None,
            episode=request.episode,
        )

    @app.get("/api/dqn")
    def dqn_info() -> DqnInfo:
        """Kayıtlı DQN'in görmediği haritalardaki başarısı (yoksa 404)."""
        path = models_dir / DQN_INFO
        if not path.exists() or not (models_dir / DQN_WEIGHTS).exists():
            raise not_found(DqnMissing("dqn"))
        return DqnInfo.model_validate_json(path.read_text(encoding="utf-8"))

    def human_view(game: HumanGame, with_advice: bool) -> HumanView:
        outcome = game.recorder.outcome
        return HumanView(
            id=game.id,
            seed=game.seed,
            frame=frame_view(game.last_frame),
            done=game.recorder.done,
            outcome=outcome.value if outcome is not None else None,
            advice=game.advice() if with_advice else None,
        )

    @app.post("/api/human")
    def human_new(request: HumanNewRequest) -> HumanView:
        """Human modu (karar 4.4): yeni bir oyun açar; oyun sunucuda yaşar."""
        try:
            run = repo.require_complete(request.run)
        except (RunNotFound, RunIncomplete) as error:
            raise not_found(error) from error
        return human_view(games.new(run, request.seed), request.advice)

    @app.post("/api/human/{game_id}/step")
    def human_step(game_id: str, request: HumanStepRequest) -> HumanView:
        try:
            game = games.step(game_id, Action[request.action])
        except GameNotFound as error:
            raise not_found(error) from error
        except GameOver as error:
            raise HTTPException(
                status_code=409, detail="This game is over. Start a new one to keep playing."
            ) from error
        return human_view(game, request.advice)

    # ------------------------------------------------------------------ canlı eğitim (4a-3)
    def conflict(message: str) -> HTTPException:
        return HTTPException(status_code=409, detail=message)

    def level_not_found(error: UnknownLevel) -> HTTPException:
        return HTTPException(status_code=404, detail=f"Level '{error}' was not found in maps/.")

    def current_training() -> LiveTraining:
        try:
            return live.require()
        except NoTraining as error:
            raise HTTPException(status_code=404, detail="No training has been started.") from error

    @app.get("/api/levels")
    def levels() -> list[LevelView]:
        return level_views()

    @app.get("/api/training/target")
    def training_target(level: str, seed: int, guard_enabled: bool = True) -> LiveTarget:
        try:
            return live.target(level, seed, guard_enabled)
        except UnknownLevel as error:
            raise level_not_found(error) from error

    @app.get("/api/training")
    def training_status() -> LiveStatus | None:
        return live.current.status() if live.current is not None else None

    @app.post("/api/training")
    def training_start(request: LiveRequest) -> LiveStatus:
        try:
            return live.start(request).status()
        except UnknownLevel as error:
            raise level_not_found(error) from error
        except TrainingBusy as error:
            raise conflict(
                f"Training '{error}' is still running. Stop it or wait until it finishes."
            ) from error
        except RunExists as error:
            raise conflict(
                f"models/{error}/ already exists. Confirm the overwrite or choose another seed."
            ) from error

    def control(action) -> LiveStatus:
        training = current_training()
        try:
            action(training)
        except WrongState as error:
            raise conflict(str(error)) from error
        return training.status()

    @app.post("/api/training/pause")
    def training_pause() -> LiveStatus:
        return control(lambda t: t.pause())

    @app.post("/api/training/resume")
    def training_resume() -> LiveStatus:
        return control(lambda t: t.resume())

    @app.post("/api/training/stop")
    def training_stop() -> LiveStatus:
        return control(lambda t: t.stop())

    @app.put("/api/training/speed")
    def training_speed(request: SpeedRequest) -> LiveStatus:
        return control(lambda t: t.set_speed(request.speed, request.sample_every))

    @app.post("/api/training/advance")
    def training_advance(episode: int) -> LiveStatus:
        return control(lambda t: t.advance(episode))

    @app.get("/api/training/sample")
    def training_sample() -> LiveSample:
        sample = current_training().sample()
        if sample is None:
            raise HTTPException(status_code=404, detail="No episode has been recorded yet.")
        return sample

    @app.websocket("/ws/training")
    async def training_socket(socket: WebSocket) -> None:
        """Karar 8.1: yalnızca canlı eğitim için tek WebSocket; sunucu durumu iter.

        Eğitim iş parçacığının güncellediği durum düzenli aralıklarla okunur ve yalnızca değişen
        kısım gönderilir: yeni grafik noktaları, yeni ısı haritası. Böylece eğitim, tarayıcının
        mesajları okumasını hiç beklemez.
        """
        await socket.accept()

        async def send_snapshot(training: LiveTraining | None) -> int:
            points = training.points_since(0) if training else []
            status = training.status() if training else None
            snapshot = LiveSnapshotMessage(status=status, points=points)
            await socket.send_text(snapshot.model_dump_json())
            return len(points)

        # Tarayıcı mesaj göndermez; tek beklenen "bağlantı kapandı" bildirimidir. Bunu ayrı bir
        # görevle dinlemek, sekme kapanınca döngünün bir sonraki gönderimi beklemeden bitmesini
        # sağlar.
        receive = asyncio.ensure_future(socket.receive())

        async def send_maps(training: LiveTraining | None, sent_version: int) -> int:
            """Isı haritası değiştiyse gönderir; gönderilen sürümü döndürür."""
            if training is None:
                return sent_version
            version, episode, maps = training.maps()
            if maps is not None and version != sent_version:
                message = LiveMapsMessage(version=version, episode=episode, maps=maps)
                await socket.send_text(message.model_dump_json())
            return version

        try:
            training = live.current
            sent_points = await send_snapshot(training)
            sent_maps = await send_maps(training, 0)
            while True:
                done, _ = await asyncio.wait({receive}, timeout=LIVE_POLL_SECONDS)
                if receive in done:
                    if receive.result()["type"] == "websocket.disconnect":
                        return
                    receive = asyncio.ensure_future(socket.receive())  # Başka mesajlar yok sayılır
                if live.current is not training:
                    # Bu sırada yeni bir eğitim başlatıldı: baştan anlık durum.
                    training = live.current
                    sent_points = await send_snapshot(training)
                    sent_maps = await send_maps(training, 0)
                elif training is not None:
                    # Harita ilerlemeden önce: "finished" geldiğinde son harita da gelmiş olur.
                    sent_maps = await send_maps(training, sent_maps)
                    points = training.points_since(sent_points)
                    progress = LiveProgressMessage(status=training.status(), points=points)
                    await socket.send_text(progress.model_dump_json())
                    sent_points += len(points)
        except (WebSocketDisconnect, RuntimeError, OSError):
            return  # Bağlantı koptu; eğitim etkilenmez
        finally:
            receive.cancel()

    if web_dir is not None and web_dir.is_dir():
        # API yollarından SONRA bağlanır; yoksa "/" her isteği yakalardı.
        app.mount("/", WebFiles(directory=web_dir, html=True), name="web")
    return app
