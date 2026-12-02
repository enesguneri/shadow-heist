"""FastAPI uygulaması: REST uç noktaları ve `web/` klasörünün statik sunumu.

Uç noktalar (Sprint 4a-1):
    GET /api/health                            bağlantı yoklaması
    GET /api/runs                              eğitim listesi
    GET /api/runs/{run}                        eğitim bilgisi + harita
    GET /api/runs/{run}/history                tüm bölüm özetleri (sütun sütun)
    GET /api/runs/{run}/value-map              son Q-tablosundan ısı ve politika haritası
    GET /api/runs/{run}/episodes/{n}           bölüm N: kareler + o anki ısı/politika haritası

Yeniden simülasyon birkaç saniye sürebilen, CPU'yu kullanan bir iştir. Bu yüzden uç noktalar
`async def` değil düz `def` olarak tanımlandı: FastAPI onları ayrı bir iş parçacığında çalıştırır ve
sunucu bu sırada başka istekleri (ör. bölüm listesi) cevaplamaya devam eder.
"""

import zipfile
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from shadow_heist.server.protocol import AgentMaps, EpisodeView, HistoryView, RunDetail, RunSummary
from shadow_heist.server.runs import (
    ACTION_NAMES,
    EpisodeNotFound,
    RunIncomplete,
    RunNotFound,
    RunRepository,
    history_view,
)
from shadow_heist.training.run_files import MODELS_DIR

WEB_DIR = MODELS_DIR.parent / "web"


def create_app(models_dir: Path = MODELS_DIR, web_dir: Path | None = WEB_DIR) -> FastAPI:
    """Testler kendi geçici `models` klasörünü verebilsin diye uygulama bir fabrika ile kurulur."""
    app = FastAPI(title="Shadow Heist", docs_url="/api/docs", redoc_url=None)
    repo = RunRepository(models_dir)

    def not_found(error: LookupError) -> HTTPException:
        messages = {
            RunNotFound: f"Training run '{error}' was not found in models/.",
            RunIncomplete: f"Training run '{error}' is incomplete (no q_final.npz or history.csv).",
            EpisodeNotFound: f"Episode {error} is outside this training run.",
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

    if web_dir is not None and web_dir.is_dir():
        # API yollarından SONRA bağlanır; yoksa "/" her isteği yakalardı.
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
    return app
