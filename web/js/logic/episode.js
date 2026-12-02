// Bir bölümün kareleri üzerinde çizim yapmayan hesaplar (Q paneli, olay işaretleri, faz).

/** En büyük Q-değerine sahip eylemlerin indisleri (eşitlikte hepsi: ajan eşitlikte rastgele seçer). */
export function bestActions(qValues) {
  if (!qValues || qValues.length === 0) return [];
  const max = Math.max(...qValues);
  return qValues.flatMap((v, i) => (v === max ? [i] : []));
}

/**
 * k. karede "şimdi verilecek karar" (karar 5.7 varsayımı): bir sonraki hamle seçilirken ajanın
 * baktığı Q-değerleri. Bu bilgi k+1. karede saklıdır. Son karede karar yoktur → null.
 */
export function decisionAt(frames, k, actions) {
  const next = frames[k + 1];
  if (!next || next.action === null) return null;
  return {
    qValues: next.q_values,
    chosen: actions.indexOf(next.action),
    best: bestActions(next.q_values),
    explored: next.explored,
  };
}

export const EVENT_KINDS = {
  treasure: { symbol: "◆", label: "Treasure taken" },
  spotted: { symbol: "!", label: "Spotted by the guard" },
  heard: { symbol: "?", label: "Heard by the guard" },
  slip: { symbol: "~", label: "Slipped sideways" },
};

/** Zaman çubuğundaki olay işaretleri (karar 3.5): [{ step, kind }], adım sırasıyla. */
export function eventMarkers(frames) {
  const events = [];
  for (let k = 1; k < frames.length; k++) {
    const frame = frames[k];
    if (frame.has_item && !frames[k - 1].has_item) events.push({ step: k, kind: "treasure" });
    if (frame.spotted) events.push({ step: k, kind: "spotted" });
    if (frame.heard) events.push({ step: k, kind: "heard" });
    if (frame.slipped) events.push({ step: k, kind: "slip" });
  }
  return events;
}

/** Isı haritasında gösterilecek faz (karar 5.2). "auto" oynatılan karenin has_item durumunu izler. */
export function phaseFor(mode, frame) {
  if (mode === "off") return null;
  if (mode === "auto") return frame && frame.has_item ? "after" : "before";
  return mode;
}
