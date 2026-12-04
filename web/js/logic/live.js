// Live training modunun çizim yapmayan hesapları (kararlar 2.1–2.6).

export const MAX_EPISODES = 200_000; // Sunucudaki sınırla aynı (protocol.py: LiveRequest)

/** Bölüm sayısı kutusu: "50 000", "50,000" kabul edilir; 1..MAX_EPISODES dışı null. */
export function parseEpisodes(text) {
  const clean = String(text).trim().replace(/[\s,._]/g, "");
  if (!/^\d+$/.test(clean)) return null;
  const n = Number(clean);
  return n >= 1 && n <= MAX_EPISODES ? n : null;
}

/** "2 min 04 s", "38 s", "1 h 02 min". */
export function formatDuration(seconds) {
  const s = Math.max(0, Math.round(seconds));
  if (s < 60) return `${s} s`;
  if (s < 3600) return `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")} s`;
  return `${Math.floor(s / 3600)} h ${String(Math.floor((s % 3600) / 60)).padStart(2, "0")} min`;
}

/**
 * Tarayıcı şimdi en yeni örnek bölümü istemeli mi? (karar 2.1)
 * Watch: eğitim bizi bekler, her yeni bölüm hemen alınır. Sample: oynatılan bölüm bitince en yeni örnek
 * alınır, aradakiler atlanır. Full speed: sahne durur, örnek alınmaz.
 */
export function shouldFetchSample(status, shownEpisode, idle) {
  if (!status || status.latest_sample === null || status.latest_sample === shownEpisode) return false;
  if (status.speed === "full") return false;
  return status.speed === "watch" || idle;
}

/** Ortalama getiri grafiğinin dikey aralığı: veriyi ve 0'ı kapsar, 50'nin katlarına yuvarlanır. */
export function returnRange(points) {
  const values = points.map((p) => p.mean_return);
  const lo = Math.min(0, ...values);
  const hi = Math.max(0, ...values);
  const floor = Math.floor(lo / 50) * 50;
  const ceil = Math.ceil(hi / 50) * 50;
  return [floor, ceil === floor ? floor + 50 : ceil];
}

/** SVG polyline noktaları: x = bölüm (0..xMax), y = değer (yMin alt, yMax üst). */
export function polylinePoints(points, key, { xMax, yMin, yMax, width, height }) {
  return points
    .map((p) => {
      const x = (p.episode / Math.max(1, xMax)) * width;
      const y = height - ((p[key] - yMin) / (yMax - yMin)) * height;
      return `${round(x)},${round(y)}`;
    })
    .join(" ");
}

function round(v) {
  return Math.round(v * 10) / 10;
}

/** Durum satırı: eğitim ne yapıyor? */
export function stateText(status) {
  switch (status.state) {
    case "running":
      return status.waiting_for_viewer ? "Waiting for this episode to finish playing" : "Training";
    case "paused":
      return "Paused";
    case "evaluating":
      return `Evaluating ${status.evaluating_agent ?? ""} (greedy, no exploration)`.replace("  ", " ");
    case "finished":
      return "Training complete";
    case "stopped":
      return `Stopped at episode ${status.done.toLocaleString("en-US")} · saved as incomplete`;
    default:
      return "Training failed";
  }
}
