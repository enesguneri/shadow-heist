// Compare stages (Sprint 4e, kararlar 4e.1–4e.6): eğitimin dört anındaki ajanı yan yana oynatmanın saf kuralları.

const int = (n) => Number(n).toLocaleString("en-US");
const OUTCOME_TEXT = { escaped: "Escaped", detected: "Detected", caught: "Caught", timeout: "Ran out of time" };

/** Aşamanın başlığı: ilk aşama eğitimsiz başlangıç, son aşama eğitimin sonu. */
export function stageTitle(stage) {
  if (stage.episode === 0) return "Start · untrained";
  if (stage.final) return `End of training · episode ${int(stage.episode)}`;
  return `Episode ${int(stage.episode)}`;
}

/** 100 test bölümündeki oranlar (karar 4e.4). */
export function stageRates(stage, episodes) {
  const pct = (x) => `${Math.round(x * 100)}%`;
  return `In ${episodes} test episodes: treasure ${pct(stage.treasure_rate)} · escaped ${pct(stage.success_rate)}`;
}

/**
 * Ortak oynatma çubuğunun k. adımında bir aşamanın göstereceği kare. Bölümü bitmiş aşama son karesinde bekler
 * (karar 4e.5). `done`: bu aşamanın bölümü bitti mi.
 */
export function frameAt(frames, k) {
  const index = Math.min(k, frames.length - 1);
  return { index, done: k >= frames.length - 1 };
}

/** Aşamanın altındaki durum satırı: oynarken adım, bitince sonuç. */
export function playStatus(play, k) {
  const { done } = frameAt(play.frames, k);
  if (!done) return `step ${Math.min(k, play.steps)} / ${play.steps}`;
  return `${OUTCOME_TEXT[play.outcome] ?? play.outcome} after ${play.steps} steps`;
}

/** Ortak oynatıcının uzunluğu: en uzun bölüm. */
export function longestFrames(plays) {
  return plays.reduce((best, p) => (p.frames.length > best.length ? p.frames : best), []);
}
