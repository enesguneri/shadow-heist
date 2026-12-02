// Bölüm özetleri (sunucudan sütun sütun gelir: history.outcome[i], history.steps[i] …) üzerinde hesaplar.

export const PAGE_SIZE = 100;
export const OUTCOME_FILTERS = ["all", "escaped", "detected", "caught", "timeout"];

export function episodeCount(history) {
  return history.outcome.length;
}

/** Filtreye uyan bölüm numaraları (karar 3.2). */
export function filterEpisodes(history, filter) {
  const result = [];
  for (let i = 0; i < history.outcome.length; i++) {
    if (filter === "all" || history.outcome[i] === filter) result.push(i);
  }
  return result;
}

export function pageCount(total, size = PAGE_SIZE) {
  return Math.max(1, Math.ceil(total / size));
}

export function pageOf(items, page, size = PAGE_SIZE) {
  return items.slice(page * size, page * size + size);
}

/** Bir bölümün, filtrelenmiş listedeki sayfası (listede yoksa null). */
export function pageContaining(items, episode, size = PAGE_SIZE) {
  const index = items.indexOf(episode);
  return index < 0 ? null : Math.floor(index / size);
}

/** Hızlı atlama düğmeleri (karar 3.3). Bulunamazsa null. */
export function quickJumps(history) {
  const firstEscape = history.outcome.indexOf("escaped");
  const firstPickup = history.picked_item.indexOf(true);
  const n = episodeCount(history);
  return {
    firstEscape: firstEscape < 0 ? null : firstEscape,
    firstPickup: firstPickup < 0 ? null : firstPickup,
    last: n > 0 ? n - 1 : null,
  };
}

/**
 * Tüm eğitimin sonuç oranları grafiği için kovalar (karar 3.1).
 * Her kova ardışık bölümlerin ortalamasıdır: escaped, detected (detected + caught), timeout.
 */
export function outcomeBuckets(history, buckets = 300) {
  const n = episodeCount(history);
  if (n === 0) return [];
  const count = Math.min(buckets, n);
  const result = [];
  for (let b = 0; b < count; b++) {
    const start = Math.floor((b * n) / count);
    const end = Math.floor(((b + 1) * n) / count);
    let escaped = 0;
    let detected = 0;
    let timeout = 0;
    for (let i = start; i < end; i++) {
      const o = history.outcome[i];
      if (o === "escaped") escaped++;
      else if (o === "timeout") timeout++;
      else detected++;
    }
    const size = end - start;
    result.push({ start, end, escaped: escaped / size, detected: detected / size, timeout: timeout / size });
  }
  return result;
}

/** Grafikte yatay konum (0..1) → bölüm numarası. */
export function episodeAtFraction(history, fraction) {
  const n = episodeCount(history);
  const clamped = Math.max(0, Math.min(1, fraction));
  return Math.min(n - 1, Math.floor(clamped * n));
}

/** "Go to episode" kutusunun girdisi. Geçersizse null. */
export function parseEpisodeInput(text, history) {
  const cleaned = String(text).replace(/[\s,._]/g, "");
  if (!/^\d+$/.test(cleaned)) return null;
  const n = Number(cleaned);
  return n < episodeCount(history) ? n : null;
}

/** Yeniden simülasyonun başlayacağı kontrol noktası ve yeniden koşulacak bölüm sayısı (ekran 5). */
export function replayPlan(episode, checkpointEvery) {
  const checkpoint = Math.floor(episode / checkpointEvery) * checkpointEvery;
  return { checkpoint, rerun: episode - checkpoint };
}
