// Ara değer (tween) hesapları (Sprint 4b-1). Çizim yapmaz; sahne bu fonksiyonları her karede çağırır.
// Animasyon yalnızca görüntüyü yumuşatır, veriyi değiştirmez: hedef değer her zaman sunucudan gelen karenin değeridir (karar 4b.6).

/** Oynatırken bir adımın ne kadarı hareketle geçsin (kalan kısımda karakter hedef hücrede durur). */
export const MOVE_SHARE = 0.8;
export const HEAT_FADE_MS = 400;
export const COLOR_FADE_MS = 250;
export const ARROW_TURN_MS = 300;

export function clamp01(t) {
  return Math.max(0, Math.min(1, t));
}

/** Yavaş başlayıp yavaş biten eğri: hareket "ışınlanma" gibi değil, kayma gibi görünür. */
export function easeInOutCubic(t) {
  const x = clamp01(t);
  return x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2;
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

/** `from` açısından `to` açısına giden en kısa farkı verir; sonuç (−π, π] aralığındadır. */
export function shortestAngle(from, to) {
  const full = 2 * Math.PI;
  let delta = (to - from) % full;
  if (delta <= -Math.PI) delta += full;
  if (delta > Math.PI) delta -= full;
  return delta;
}

/** Hedef açıyı, şu anki açıya en kısa yoldan ulaşılacak biçimde yeniden yazar (ör. 350° → 10° için +20°, −340° değil). */
export function nearestAngle(current, target) {
  return current + shortestAngle(current, target);
}

/** İki hücre arası tek adımlık bir hareket mi? Değilse (yeni bölüm, ışınlanma) kayma yapılmaz, karakter yerine konur. */
export function isSingleStep(from, to) {
  if (!from || !to) return false;
  return Math.abs(from[0] - to[0]) + Math.abs(from[1] - to[1]) <= 1;
}

/** Oynatma hızına göre hareket süresi (ms). Adım aralığı `stepMs`; hareket bunun MOVE_SHARE kadarını kaplar. */
export function moveDuration(stepMs) {
  return Math.max(0, stepMs * MOVE_SHARE);
}

/** 0 → 1 → 0 arasında salınan nabız (keşif parlaması). `period` ms cinsinden bir tam salınımın süresi. */
export function pulse(now, period) {
  return 0.5 - 0.5 * Math.cos((2 * Math.PI * now) / period);
}

/**
 * Sayı dizisi değerinde bir ara değer (konum [x, z], açı [θ], renk [r, g, b], saydamlık [a]).
 * Hareket sürerken hedef değişirse yeni hareket o anki ara değerden başlar; böylece görüntü sıçramaz.
 */
export class Tween {
  constructor(value) {
    this.from = [...value];
    this.to = [...value];
    this.start = 0;
    this.duration = 0;
  }

  value(now) {
    const t = this.duration > 0 ? easeInOutCubic((now - this.start) / this.duration) : 1;
    return this.from.map((a, i) => lerp(a, this.to[i], t));
  }

  /** Hareketin ne kadarı tamamlandı (0–1). Hareket yoksa 1. */
  progress(now) {
    return this.duration > 0 ? clamp01((now - this.start) / this.duration) : 1;
  }

  done(now) {
    return this.duration <= 0 || now - this.start >= this.duration;
  }

  /** Yeni hedefe `duration` ms'de gider. Süre 0 ya da daha azsa hemen oraya konur. */
  retarget(to, now, duration) {
    if (duration <= 0) return this.snap(to);
    this.from = this.value(now);
    this.to = [...to];
    this.start = now;
    this.duration = duration;
  }

  snap(to) {
    this.from = [...to];
    this.to = [...to];
    this.duration = 0;
  }

  /** Hedef zaten bu değer mi? (Aynı kare yeniden çizilirken hareketi baştan başlatmamak için.) */
  targets(to, epsilon = 1e-9) {
    return to.length === this.to.length && to.every((v, i) => Math.abs(v - this.to[i]) <= epsilon);
  }
}
