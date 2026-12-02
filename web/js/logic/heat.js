// Isı haritası renk ölçeği (karar 5.1, 7.3).
// Ölçek SABİT: −200 … +200, ortası 0. Böylece eğitim ilerledikçe değerin hedeften geriye yayılması
// gözle görülür; her güncellemede ölçeği yeniden ayarlamak bu yayılmayı gizlerdi.

export const HEAT_RANGE = 200;
export const HEAT_COLORS = { negative: "#C8463D", neutral: "#2A313B", positive: "#4FA3A5" };

function hexToRgb(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function rgbToHex(rgb) {
  return "#" + rgb.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("").toUpperCase();
}

function mix(from, to, t) {
  const a = hexToRgb(from);
  const b = hexToRgb(to);
  return rgbToHex(a.map((v, i) => v + (b[i] - v) * t));
}

/** Bir V(s) değerinin rengi. Bilinmeyen hücre (null/undefined/NaN) için null döner. */
export function heatColor(value, colors = HEAT_COLORS) {
  if (value === null || value === undefined || Number.isNaN(value)) return null;
  const t = Math.max(-1, Math.min(1, value / HEAT_RANGE));
  return t < 0 ? mix(colors.neutral, colors.negative, -t) : mix(colors.neutral, colors.positive, t);
}
