// Trained agent ve Human modlarının çizim yapmayan hesapları (kararlar 4.1–4.6).

/** Rastgele müze numarası. 1000–1099 DQN'in eğitim haritalarıdır; "görmediği müze" sözü doğru kalsın diye atlanır. */
export const FIRST_UNSEEN_MUSEUM = 2000;

export function randomMuseumNumber(random = Math.random) {
  return FIRST_UNSEEN_MUSEUM + Math.floor(random() * (1_000_000 - FIRST_UNSEEN_MUSEUM));
}

export const MAX_SEED = 2 ** 31 - 1; // Sunucudaki sınırla aynı (protocol.py: Seed)

/** Klavye tuşunu eyleme çevirir (karar 4.4): oklar / WASD hareket, Space bekle. Diğer tuşlar null. */
export function keyToAction(key) {
  const map = {
    ArrowUp: "UP", ArrowDown: "DOWN", ArrowLeft: "LEFT", ArrowRight: "RIGHT",
    w: "UP", s: "DOWN", a: "LEFT", d: "RIGHT", " ": "WAIT",
  };
  return map[key.length === 1 ? key.toLowerCase() : key] ?? null;
}

/** Seed kutusundaki metni sayıya çevirir; geçersizse null ("1 234" ve "1,234" kabul edilir). */
export function parseSeed(text) {
  const clean = String(text).trim().replace(/[\s,._]/g, "");
  if (!/^\d+$/.test(clean)) return null;
  const n = Number(clean);
  return n <= MAX_SEED ? n : null;
}

/** "Next episode": bir sonraki seed (sınırda başa döner). */
export function nextSeed(seed) {
  return seed >= MAX_SEED ? 0 : seed + 1;
}

export function randomSeed(random = Math.random) {
  return Math.floor(random() * 1_000_000); // Kısa, okunup yazılabilir seed'ler
}

/** Oturum sayacı: { escaped, detected, caught, timeout }. Yeni nesne döndürür. */
export function addOutcome(tally, outcome) {
  return { ...tally, [outcome]: (tally[outcome] ?? 0) + 1 };
}

export function tallyTotal(tally) {
  return Object.values(tally).reduce((sum, n) => sum + n, 0);
}

/** Oran metni: 0 bölümde "–", aksi hâlde tam sayı yüzde. */
export function rateText(count, total) {
  return total === 0 ? "–" : `${Math.round((100 * count) / total)}%`;
}

/** Değerlendirme raporlarından ajanın kaçış oranı metni ("99.0%"); rapor yoksa null. */
export function evaluationRate(evaluation, agent) {
  const report = evaluation?.reports.find((r) => r.agent === agent);
  return report ? `${(report.success_rate * 100).toFixed(1)}%` : null;
}

/** Bitmiş bir bölümün özeti (insan sonuç penceresi, karar 4.6). */
export function resultSummary(frames, outcome) {
  const last = frames[frames.length - 1];
  const steps = last.step;
  const titles = {
    escaped: `Escaped in ${steps} steps`,
    detected: `Detected after ${steps} steps`,
    caught: `Caught after ${steps} steps`,
    timeout: `Out of time after ${steps} steps`,
  };
  const spotted = frames.filter((f) => f.spotted).length;
  return {
    title: titles[outcome] ?? `Episode over after ${steps} steps`,
    totalReward: last.total_reward,
    treasure: last.has_item,
    spotted,
  };
}
