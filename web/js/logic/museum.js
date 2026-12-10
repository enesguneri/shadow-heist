// Müzenin yerleşimi ve karakter duruşları için çizim yapmayan hesaplar (Sprint 4c).
// Hepsi süstür: hangi hücrenin duvar, gölge ya da çıkış olduğu yalnızca sunucudan gelen haritadan okunur.

const isWall = (rows, r, c) => (rows[r]?.[c] ?? "#") === "#";

/**
 * Duvar hücresinin nasıl çizileceği:
 *   back    kuzey ve doğu kenar: yüksek duvar. Kamera güneybatıda olduğu için hiçbir hücreyi kapatmaz.
 *   front   güney ve batı kenar: alçak duvar, arkasındaki hücreler görünsün diye.
 *   statue  dört yanı zemin olan tek duvar: heykel kaidesi.
 *   planter diğer iç duvarlar: çiçeklik.
 */
export function wallKind(rows, r, c) {
  if (r === 0 || c === rows[0].length - 1) return "back";
  if (r === rows.length - 1 || c === 0) return "front";
  const alone = !isWall(rows, r - 1, c) && !isWall(rows, r + 1, c) && !isWall(rows, r, c - 1) && !isWall(rows, r, c + 1);
  return alone ? "statue" : "planter";
}

/** Dış kenarda olmayan duvar mı? (Çiçekliklerin birleşmesi için.) */
export function isInnerWall(rows, r, c) {
  return r > 0 && c > 0 && r < rows.length - 1 && c < rows[0].length - 1 && isWall(rows, r, c);
}

/** Giriş, kuzey duvarının hemen önündeyse oraya kapı çizilebilir. */
export function hasDoor(start) {
  return start[0] === 1;
}

/** Tablo asılacak yerler: önü zemin olan arka duvarlar, birer atlayarak; kapının yanına asılmaz. */
export function paintingSlots(rows, start) {
  const slots = [];
  const width = rows[0].length;
  for (let c = 1; c < width - 1; c += 2) {
    const nearDoor = hasDoor(start) && Math.abs(c - start[1]) <= 1;
    if (!nearDoor && !isWall(rows, 1, c)) slots.push({ wall: "north", at: c });
  }
  for (let r = 2; r < rows.length - 1; r += 2) {
    if (!isWall(rows, r, width - 2)) slots.push({ wall: "east", at: r });
  }
  return slots;
}

const HEADING = { UP: 0, LEFT: Math.PI / 2, DOWN: Math.PI, RIGHT: -Math.PI / 2 };

/** Hırsızın baktığı yön: gerçekten yaptığı hareketin yönü (kayma dahil). Beklediyse null: yönünü korur. */
export function headingFor(executedAction) {
  return HEADING[executedAction] ?? null;
}

/** Yürüyüş: adımın `progress` (0–1) anında bacak açısı ve yükselme. Adım başında ve sonunda ikisi de 0. */
export function stride(progress, side) {
  return {
    swing: Math.sin(Math.PI * progress) * 0.75 * side,
    lift: Math.abs(Math.sin(2 * Math.PI * progress)) * 0.04,
  };
}

/**
 * İzdüşümü alınmış noktaları ekrana sığdıran ortografik çerçeve. `points`: kamera düzleminde [x, y];
 * `aspect`: tuvalin en/boy oranı. Noktaların hepsi çerçevenin içinde kalır, oran bozulmaz.
 */
export function fitFrame(points, aspect, margin = 1.03) {
  const xs = points.map((p) => p[0]);
  const ys = points.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const halfHeight = Math.max((y1 - y0) / 2, (x1 - x0) / 2 / aspect) * margin;
  const halfWidth = halfHeight * aspect;
  const [cx, cy] = [(x0 + x1) / 2, (y0 + y1) / 2];
  return { left: cx - halfWidth, right: cx + halfWidth, top: cy + halfHeight, bottom: cy - halfHeight };
}
