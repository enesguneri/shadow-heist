"""Sunucu ↔ tarayıcı mesaj kontratı (Pydantic şemaları).

Tarayıcı hiçbir oyun kuralı hesaplamaz; yalnızca burada tanımlanan verileri çizer.
Konumlar her yerde `[satır, sütun]` biçimindedir ((0, 0) sol üst köşe). Eylemler ve yönler
adlarıyla (`"UP"`, `"NORTH"`) gönderilir; böylece tarayıcı tarafı Python'daki sıralamaya
bağımlı kalmaz.
"""

from pydantic import BaseModel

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
