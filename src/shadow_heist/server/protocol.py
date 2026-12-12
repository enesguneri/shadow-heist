"""Sunucu ↔ tarayıcı mesaj kontratı (Pydantic şemaları).

Tarayıcı hiçbir oyun kuralı hesaplamaz; yalnızca burada tanımlanan verileri çizer.
Konumlar her yerde `[satır, sütun]` biçimindedir ((0, 0) sol üst köşe). Eylemler ve yönler
adlarıyla (`"UP"`, `"NORTH"`) gönderilir; böylece tarayıcı tarafı Python'daki sıralamaya
bağımlı kalmaz.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

Cell = tuple[int, int]


class RunSummary(BaseModel):
    """`models/` altındaki bir eğitim klasörü."""

    id: str
    level: str
    guard_enabled: bool
    seed: int
    episodes: int
    checkpoint_every: int
    complete: bool  # q_final.npz ve history.csv var mı (yarım kalmış eğitimde False)
    stopped_at: int | None = None  # Canlı eğitim erken durdurulduysa tamamlanan bölüm sayısı


class MapView(BaseModel):
    name: str
    width: int
    height: int
    rows: list[str]  # Her satır: '#' duvar, '.' zemin, '~' gölge
    start: Cell  # Giriş/çıkış
    treasure: Cell
    guard_start: Cell | None
    waypoints: list[Cell]


class RunDetail(BaseModel):
    run: RunSummary
    map: MapView
    alarm_threshold: int  # Şüphe metresinin üst sınırı (bu değere ulaşınca alarm)


class HistoryView(BaseModel):
    """Bölüm özetleri sütun sütun (50.000 satırda her satır için anahtar tekrarlanmasın diye).

    i. bölümün bilgileri her listenin i. elemanıdır.
    """

    outcome: list[str]  # escaped / detected / caught / timeout
    total_reward: list[float]
    steps: list[int]
    epsilon: list[float]
    picked_item: list[bool]


class GuardState(BaseModel):
    position: Cell
    facing: str  # NORTH / EAST / SOUTH / WEST
    mode: str  # PATROL / INVESTIGATE
    suspicion: int


class FrameView(BaseModel):
    step: int
    thief: Cell
    has_item: bool
    guard: GuardState | None
    vision: list[Cell]
    action: str | None  # Bu kareye gelmek için seçilen eylem (step 0'da yok)
    executed_action: str | None  # Kayma olduysa gerçekten yapılan eylem
    explored: bool
    q_values: list[float]  # Eylem seçilirken ajanın gördüğü Q(s, ·), Action sırasıyla
    reward: float
    total_reward: float
    slipped: bool
    spotted: bool
    heard: bool


class PhaseMap(BaseModel):
    """Bir faz (hazine öncesi / sonrası) için hücre başına bilgiler; bilinmeyen hücre = None."""

    value: list[list[float | None]]
    policy: list[list[str | None]]
    visits: list[list[int]]
    states: list[list[int]]


class AgentMaps(BaseModel):
    before: PhaseMap  # has_item = False
    after: PhaseMap  # has_item = True


class EpisodeView(BaseModel):
    episode: int
    outcome: str
    total_reward: float
    steps: int
    epsilon: float
    picked_item: bool
    actions: list[str]  # q_values dizilerinin eylem sırası
    frames: list[FrameView]
    maps: AgentMaps  # Bölüm başlamadan hemen önceki Q-tablosundan


# ------------------------------------------------ Sprint 4a-2: Trained agent + Human
AgentName = Literal["q-learning", "dqn", "shortest-path", "random"]
ActionName = Literal["UP", "DOWN", "LEFT", "RIGHT", "WAIT"]
Seed = Annotated[int, Field(ge=0, le=2**31 - 1)]  # JavaScript sayılarına sığsın diye 31 bit


class EvaluationRow(BaseModel):
    agent: str
    episodes: int
    success_rate: float  # Hazineyle kaçış
    detection_rate: float  # Alarm + yakalanma
    timeout_rate: float
    treasure_rate: float
    mean_return: float
    mean_steps: float


class EvaluationView(BaseModel):
    """Eğitim sonundaki keşifsiz değerlendirme (`evaluation.json`)."""

    seed: int  # İlk değerlendirme bölümünün tohumu; i. bölüm seed + i ile başlar
    reports: list[EvaluationRow]


class MuseumRef(BaseModel):
    """Rastgele bir müze (Sprint 6b): aynı boyut ve numara her zaman aynı haritadır."""

    size: Literal[8, 12, 16]
    number: Seed


class DqnInfo(BaseModel):
    """Kayıtlı DQN'in, eğitimde görmediği haritalardaki başarısı."""

    unseen_success: float
    maps: int
    episodes: int


class PlayRequest(BaseModel):
    run: str
    agent: AgentName
    seed: Seed
    museum: MuseumRef | None = None  # Verilirse eğitimin haritası yerine bu müzede oynanır
    # Sprint 4e: verilirse Q-learning, son tablo yerine bu bölümün kontrol noktasıyla oynar.
    episode: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _episode_needs_q_learning(self) -> "PlayRequest":
        if self.episode is not None and (self.agent != "q-learning" or self.museum is not None):
            raise ValueError("episode is only valid for the q-learning agent on the run's own map")
        return self


class PlayView(BaseModel):
    """Bir ajanın `seed` tohumlu bölümü; aynı istek her zaman aynı kareleri verir."""

    run: str
    agent: AgentName
    seed: int
    outcome: str
    total_reward: float
    steps: int
    picked_item: bool
    actions: list[str]
    frames: list[FrameView]  # Q-learning ve DQN dışındaki ajanlarda q_values boştur
    museum: MuseumRef | None = None
    map: MapView | None = None  # Yalnızca müzede oynandıysa (eğitimin haritası zaten bilinir)
    episode: int | None = None  # Kontrol noktasıyla oynandıysa o bölüm


class StageRow(BaseModel):
    """Eğitimin bir anındaki ajanın keşifsiz test sonuçları (Sprint 4e)."""

    episode: int  # Bu bölüm başlamadan önceki Q-tablosu; son aşamada eğitimin sonu
    final: bool
    success_rate: float
    treasure_rate: float
    detection_rate: float
    timeout_rate: float


class StagesView(BaseModel):
    episodes: int  # Aşama başına test bölümü
    seed: int  # İlk test bölümünün tohumu; i. bölüm seed + i
    stages: list[StageRow]


class AdviceView(BaseModel):
    """Eğitilmiş ajanın bu durumdaki görüşü (karar 4.5)."""

    actions: list[str]  # q_values dizisinin eylem sırası
    q_values: list[float]
    best: list[str]  # Açgözlü en iyi eylem(ler); eşitlikte hepsi
    known: bool  # Ajan bu durumu eğitimde hiç gördü mü (görmediyse değerler 0)


class HumanNewRequest(BaseModel):
    run: str
    seed: Seed
    advice: bool = False


class HumanStepRequest(BaseModel):
    action: ActionName
    advice: bool = False


class HumanView(BaseModel):
    """İnsan oyununun son durumu: her hamleden sonra yalnızca yeni kare gönderilir."""

    id: str
    seed: int
    frame: FrameView
    done: bool
    outcome: str | None
    advice: AdviceView | None  # İstenmediyse ya da bölüm bittiyse None


# ------------------------------------------------ Sprint 4a-3: Live training
Speed = Literal["watch", "sample", "full"]  # Karar 2.1: Watch every episode / Sample / Full speed
SampleEvery = Literal[100, 1000]
LiveState = Literal["running", "paused", "evaluating", "finished", "stopped", "failed"]


class LevelView(BaseModel):
    """Başlatma formundaki harita seçeneği (ve sahnedeki önizlemesi)."""

    map: MapView
    default_episodes: int  # Formda önerilen bölüm sayısı (Sprint 3a'daki eğitimlerle aynı)


class LiveRequest(BaseModel):
    """Karar 2.2: yalnızca harita, gardiyan, bölüm sayısı ve seed; α, γ, ε varsayılan."""

    level: str
    guard_enabled: bool = True
    episodes: Annotated[int, Field(ge=1, le=200_000)]
    seed: Seed
    speed: Speed = "sample"
    sample_every: SampleEvery = 1000
    overwrite: bool = False  # Klasör varsa üzerine yazma onayı (karar 2.4, ekran 8c)


class LiveTarget(BaseModel):
    """Başlatmadan önce: eğitim hangi klasöre yazılacak, orada zaten bir eğitim var mı?"""

    run_id: str
    exists: bool
    episodes: int | None  # Var olan eğitimin bölüm sayısı
    stopped_at: int | None


class SpeedRequest(BaseModel):
    speed: Speed
    sample_every: SampleEvery = 1000


class LiveWindow(BaseModel):
    """Son bölümlerin (en fazla 200) özeti (karar 2.5)."""

    size: int
    escaped: float
    detected: float  # Alarm + yakalanma
    timeout: float
    mean_return: float


class LivePoint(BaseModel):
    """Grafiğin bir noktası: `episode` bölüm bittiğinde son 200 bölümün durumu."""

    episode: int
    escaped: float
    detected: float
    timeout: float
    mean_return: float


class LiveStatus(BaseModel):
    state: LiveState
    run_id: str
    level: str
    guard_enabled: bool
    seed: int
    episodes: int  # Hedef bölüm sayısı
    done: int  # Tamamlanan bölüm sayısı
    alarm_threshold: int  # Şüphe metresinin üst sınırı (örnek bölümün gardiyan paneli için)
    epsilon: float
    speed: Speed
    sample_every: int
    episodes_per_second: float
    elapsed: float  # Saniye (duraklatılan süre sayılmaz)
    window: LiveWindow
    latest_sample: int | None  # Kaydedilmiş en yeni örnek bölüm (Watch / Sample)
    waiting_for_viewer: bool  # Watch modunda eğitim, bölümün oynatılmasının bitmesini bekliyor
    maps_version: int
    evaluating_agent: str | None
    evaluation: list[EvaluationRow] | None
    error: str | None


class LiveSample(BaseModel):
    """Örnek olarak kaydedilen bir eğitim bölümü (öğrenme dahil, gerçek eğitimin bir parçası)."""

    episode: int
    outcome: str
    total_reward: float
    steps: int
    epsilon: float
    actions: list[str]
    frames: list[FrameView]


class LiveSnapshotMessage(BaseModel):
    """WebSocket'e bağlanınca ilk mesaj: durum + o ana kadarki tüm grafik noktaları."""

    type: Literal["snapshot"] = "snapshot"
    status: LiveStatus | None  # Hiç eğitim başlatılmadıysa None
    points: list[LivePoint]


class LiveProgressMessage(BaseModel):
    type: Literal["progress"] = "progress"
    status: LiveStatus
    points: list[LivePoint]  # Yalnızca bir önceki mesajdan sonra eklenenler


class LiveMapsMessage(BaseModel):
    """Isı haritası en fazla saniyede bir gönderilir (karar 2 varsayımı)."""

    type: Literal["maps"] = "maps"
    version: int
    episode: int  # Haritanın hesaplandığı andaki tamamlanmış bölüm sayısı
    maps: AgentMaps
