"""Sunucu ↔ tarayıcı mesaj kontratı (Pydantic şemaları).

Tarayıcı hiçbir oyun kuralı hesaplamaz; yalnızca burada tanımlanan verileri çizer.
Konumlar her yerde `[satır, sütun]` biçimindedir ((0, 0) sol üst köşe). Eylemler ve yönler
adlarıyla (`"UP"`, `"NORTH"`) gönderilir; böylece tarayıcı tarafı Python'daki sıralamaya
bağımlı kalmaz.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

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
AgentName = Literal["q-learning", "shortest-path", "random"]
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


class PlayRequest(BaseModel):
    run: str
    agent: AgentName
    seed: Seed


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
    frames: list[FrameView]  # Q-learning dışındaki ajanlarda q_values boştur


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
