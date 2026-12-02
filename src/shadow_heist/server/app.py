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
    POST /api/human                            yeni insan oyunu → başlangıç karesi
    POST /api/human/{id}/step                  insanın hamlesi → yeni kare (+ istenirse tavsiye)

Yeniden simülasyon birkaç saniye sürebilen, CPU'yu kullanan bir iştir. Bu yüzden uç noktalar
`async def` değil düz `def` olarak tanımlandı: FastAPI onları ayrı bir iş parçacığında çalıştırır ve
sunucu bu sırada başka istekleri (ör. bölüm listesi) cevaplamaya devam eder.
"""

import zipfile
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from shadow_heist.env.actions import Action
from shadow_heist.server.protocol import (
    AgentMaps,
    EpisodeView,
    EvaluationView,
    HistoryView,
    HumanNewRequest,
    HumanStepRequest,
    HumanView,
    PlayRequest,
    PlayView,
    RunDetail,
    RunSummary,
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
)
from shadow_heist.server.sessions import GameNotFound, GameOver, HumanGame, HumanGames, play
from shadow_heist.training.run_files import MODELS_DIR

WEB_DIR = MODELS_DIR.parent / "web"


def create_app(models_dir: Path = MODELS_DIR, web_dir: Path | None = WEB_DIR) -> FastAPI:
    """Testler kendi geçici `models` klasörünü verebilsin diye uygulama bir fabrika ile kurulur."""
    app = FastAPI(title="Shadow Heist", docs_url="/api/docs", redoc_url=None)
    repo = RunRepository(models_dir)
    games = HumanGames()

    def not_found(error: LookupError) -> HTTPException:
        messages = {
            RunNotFound: f"Training run '{error}' was not found in models/.",
            RunIncomplete: f"Training run '{error}' is incomplete (no q_final.npz or history.csv).",
            EpisodeNotFound: f"Episode {error} is outside this training run.",
            EvaluationMissing: (
                f"No evaluation is saved for '{error}'. Create it with: "
                f"python -m shadow_heist.cli.evaluate --run {error}"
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
        result = play(run, request.agent, request.seed)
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
        )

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

    if web_dir is not None and web_dir.is_dir():
        # API yollarından SONRA bağlanır; yoksa "/" her isteği yakalardı.
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
    return app
