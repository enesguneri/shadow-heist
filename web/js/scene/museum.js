// Müze: zemin, duvarlar, halılar, tablolar, kapı ve hazine (Sprint 4c). Haritanın hangi hücresinin ne olduğu
// sunucudan gelir; buradaki her şey onun görünüşüdür. Sabit parçalar StaticMesh ile birleştirilir.
// 4e: zemin karoları, duvarlar ve halılar soluk resim dokuları taşır; tablolar Antigravity CLI ile üretilmiş özgün resimler.

import * as THREE from "../../vendor/three/three.module.js";
import { hasDoor, isInnerWall, paintingSlots, wallKind } from "../logic/museum.js";
import { StaticMesh, beamMaterial, canvasTexture, seededRandom, sharedTexture, standard } from "./parts.js";

export const FLOOR_TOP = 0.04;
export const BACK_WALL_HEIGHT = 1.5;
const FRONT_WALL_HEIGHT = 0.22;
const PLANTER_HEIGHT = 0.6;
const EDGE = 0.2; // Dış duvarların kalınlığı (hücrenin iç kenarında)

const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);

/** `color(name)`: theme.css'teki --scene-<name> rengi. Döner: { group, treasure } (treasure dönen mücevher ve ışığı). */
export function buildMuseum(map, color) {
  const group = new THREE.Group();
  const solid = new StaticMesh(); // gölge düşüren parçalar
  const floor = new StaticMesh(); // yalnızca gölge alan zemin
  // 4e: dokulu yüzeyler ayrı birleştirilir (her biri kendi dokusuyla tek çizim çağrısı).
  const tiles = new StaticMesh(); // mermer karolar
  const walls = new StaticMesh(); // duvar kâğıdı
  const carpets = new StaticMesh(); // halı dokusu
  const parts = { solid, floor, tiles, walls, carpets };
  const { rows } = map;
  const [height, width] = [rows.length, rows[0].length];

  // Kaide
  solid.add(box(width - 0.8, 0.5, height - 0.8), color("base"), (width - 1) / 2, -0.3, (height - 1) / 2);
  solid.add(box(width - 0.74, 0.05, height - 0.74), color("trim"), (width - 1) / 2, -0.12, (height - 1) / 2);

  rows.forEach((line, r) => {
    [...line].forEach((ch, c) => {
      if (ch === "#") return addWall(parts, rows, r, c, color);
      addTile(tiles, r, c, color((r + c) % 2 ? "floor" : "floor-alt"));
      if (ch === "~") addCarpet(carpets, rows, r, c, color);
    });
  });
  addPaintings(group, solid, rows, map.start, color);
  addExit(group, solid, floor, map.start, color);
  const treasure = addTreasure(group, solid, map.treasure, color);

  group.add(
    solid.build({ cast: true, receive: true }),
    walls.build({ cast: true, receive: true, roughness: 0.85, map: sharedTexture("wall-damask.jpg") }),
    floor.build({ cast: false, receive: true, roughness: 0.55 }),
    tiles.build({ cast: false, receive: true, roughness: 0.42, map: sharedTexture("floor-marble.jpg") }),
    carpets.build({ cast: false, receive: true, roughness: 0.95, map: sharedTexture("weave.jpg") }),
  );
  return { group, treasure };
}

/** Mermer karo: her hücrede levhanın başka bir çeyreği, başka bir yöne dönük (aynı harita hep aynı görünür). */
function addTile(tiles, r, c, tint) {
  const random = seededRandom(r * 13 + c * 7 + 1);
  const pick = () => (random() < 0.5 ? 0 : 0.5);
  const uv = { scale: 0.5, offset: [pick(), pick()], quarter: Math.floor(random() * 4) };
  tiles.add(box(0.985, 0.08, 0.985), tint, c, 0, r, { uv });
}

function addWall({ solid, tiles, walls }, rows, r, c, color) {
  const kind = wallKind(rows, r, c);
  if (kind === "statue") return addStatue(solid, tiles, r, c, color);
  if (kind === "planter") return addPlanter(solid, walls, rows, r, c, color);

  // Dış duvar: hücrenin iç kenarında ince bir pano. Köşelerde iki yöndeki panonun kesişimi.
  const tall = kind === "back";
  const h = tall ? BACK_WALL_HEIGHT : FRONT_WALL_HEIGHT;
  const offset = 0.5 - EDGE / 2;
  const [lastRow, lastCol] = [rows.length - 1, rows[0].length - 1];
  const horizontal = r === 0 || r === lastRow;
  const vertical = c === 0 || c === lastCol;
  const x = !vertical ? c : c === 0 ? c + offset : c - offset;
  const z = !horizontal ? r : r === 0 ? r + offset : r - offset;
  const [sx, sz] = [vertical ? EDGE : 1, horizontal ? EDGE : 1];
  walls.add(box(sx, h, sz), color(tall ? "wall-back" : "wall"), x, h / 2, z);
  solid.add(box(sx + 0.03, 0.06, sz + 0.03), color("cap"), x, h + 0.03, z);
  if (!tall || (horizontal && vertical)) return;
  // Süpürgelik ve iki altın şerit
  for (const [y, thickness, depth, name] of [[0.11, 0.14, 0.04, "skirt"], [0.36, 0.025, 0.04, "trim"], [1.32, 0.03, 0.05, "trim"]]) {
    if (horizontal) solid.add(box(1, thickness, depth), color(name), c, y, r + 0.51);
    else solid.add(box(depth, thickness, 1), color(name), c - 0.51, y, r);
  }
}

function addPlanter(solid, walls, rows, r, c, color) {
  walls.add(box(1, PLANTER_HEIGHT, 1), color("wall"), c, PLANTER_HEIGHT / 2, r);
  solid.add(box(1, 0.07, 1), color("cap"), c, PLANTER_HEIGHT + 0.03, r);
  if (rows[r + 1][c] !== "#") solid.add(box(1, 0.1, 0.03), color("skirt"), c, 0.09, r + 0.51);
  if (rows[r][c - 1] !== "#") solid.add(box(0.03, 0.1, 1), color("skirt"), c - 0.51, 0.09, r);
  // Toprak yatağı komşu çiçekliklerle birleşir.
  const y = PLANTER_HEIGHT + 0.07;
  const rim = 0.34;
  const x0 = isInnerWall(rows, r, c - 1) ? -0.5 : -rim;
  const x1 = isInnerWall(rows, r, c + 1) ? 0.5 : rim;
  const z0 = isInnerWall(rows, r - 1, c) ? -0.5 : -rim;
  const z1 = isInnerWall(rows, r + 1, c) ? 0.5 : rim;
  solid.add(box(x1 - x0, 0.03, z1 - z0), color("soil"), c + (x0 + x1) / 2, y, r + (z0 + z1) / 2);
  const random = seededRandom(r * 31 + c * 17);
  for (let i = 0; i < 7; i++) {
    const size = 0.09 + random() * 0.06;
    const x = c + x0 + 0.08 + random() * (x1 - x0 - 0.16);
    const z = r + z0 + 0.08 + random() * (z1 - z0 - 0.16);
    solid.add(new THREE.IcosahedronGeometry(size, 1), color(i % 2 ? "leaf" : "leaf-dark"), x, y + size * 0.45, z, { scale: [1, 0.8, 1] });
  }
}

function addStatue(solid, tiles, r, c, color) {
  addTile(tiles, r, c, color("floor"));
  solid.add(box(0.84, 0.1, 0.84), color("cap"), c, 0.09, r);
  solid.add(box(0.66, 0.4, 0.66), color("stone"), c, 0.33, r);
  solid.add(box(0.76, 0.07, 0.76), color("cap"), c, 0.56, r);
  const profile = [[0.001, 0], [0.11, 0], [0.09, 0.05], [0.2, 0.2], [0.22, 0.32], [0.13, 0.45], [0.09, 0.52], [0.14, 0.58], [0.001, 0.56]];
  solid.add(new THREE.LatheGeometry(profile.map(([x, y]) => new THREE.Vector2(x, y)), 28), color("vase"), c, 0.6, r);
  solid.add(new THREE.TorusGeometry(0.218, 0.014, 8, 28), color("trim"), c, 0.9, r, { rotation: [Math.PI / 2, 0, 0] });
}

/** Gölge hücresi (hırsız burada daha zor görülür): koyu, desenli halı; komşu gölgelerle birleşir. */
function addCarpet(carpets, rows, r, c, color) {
  const dark = (dr, dc) => rows[r + dr][c + dc] === "~";
  const layer = (inset, y, name) => {
    const x0 = dark(0, -1) ? -0.5 : -inset;
    const x1 = dark(0, 1) ? 0.5 : inset;
    const z0 = dark(-1, 0) ? -0.5 : -inset;
    const z1 = dark(1, 0) ? 0.5 : inset;
    carpets.add(box(x1 - x0, 0.02, z1 - z0), color(name), c + (x0 + x1) / 2, y, r + (z0 + z1) / 2);
  };
  layer(0.44, 0.04, "carpet-edge");
  layer(0.37, 0.044, "carpet");
  const turn = { rotation: [0, Math.PI / 4, 0] };
  carpets.add(box(0.24, 0.004, 0.24), color("carpet-edge"), c, 0.0545, r, turn);
  carpets.add(box(0.13, 0.004, 0.13), color("carpet"), c, 0.0565, r, turn);
}

// Antigravity CLI ile üretilmiş özgün yağlı boya resimler (gerçek bir eser ya da kişi değil).
const PAINTINGS = ["painting-landscape.jpg", "painting-portrait.jpg", "painting-seascape.jpg", "painting-stilllife.jpg"];

function addPaintings(group, solid, rows, start, color) {
  const lastCol = rows[0].length - 1;
  paintingSlots(rows, start).forEach(({ wall, at }, n) => {
    const north = wall === "north";
    const [x, z] = north ? [at, 0.53] : [lastCol - 0.53, at];
    const angle = north ? 0 : -Math.PI / 2;
    solid.add(box(0.78, 0.6, 0.05), color("trim"), x, 0.84, z, { rotation: [0, angle, 0] });
    const picture = new THREE.Mesh(new THREE.PlaneGeometry(0.66, 0.48), new THREE.MeshStandardMaterial({ map: sharedTexture(PAINTINGS[n % PAINTINGS.length], { color: true }), roughness: 0.6 }));
    picture.position.set(north ? x : x - 0.028, 0.84, north ? z + 0.028 : z);
    picture.rotation.y = angle;
    picture.receiveShadow = true;
    group.add(picture);
  });
}

function addExit(group, solid, floor, [r, c], color) {
  // Çıkış hücresi her haritada yeşil paspasla belli olur.
  floor.add(box(0.8, 0.02, 0.8), color("exit"), c, 0.04, r);
  floor.add(box(0.68, 0.02, 0.68), color("exit-dark"), c, 0.044, r);
  const light = new THREE.PointLight(color("exit"), 2.2, 3, 1.6);
  light.position.set(c, 1.1, r + 0.1);
  group.add(light);
  if (!hasDoor([r, c])) return;
  solid.add(box(0.86, 1.2, 0.06), color("trim"), c, 0.62, r - 0.49);
  solid.add(box(0.72, 1.1, 0.07), color("door"), c, 0.57, r - 0.48);
  for (const x of [-0.17, 0.17]) {
    for (const y of [0.35, 0.82]) solid.add(box(0.25, 0.36, 0.02), color("door-panel"), c + x, y, r - 0.435);
  }
  solid.add(new THREE.SphereGeometry(0.035, 10, 8), color("trim"), c + 0.04, 0.58, r - 0.42);
  const map = canvasTexture(160, 64, (ctx, w, h) => {
    ctx.fillStyle = "#1FA35C";
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = "#fff";
    ctx.font = "bold 44px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("EXIT", w / 2, h / 2 + 2);
  });
  const sign = new THREE.Mesh(box(0.56, 0.22, 0.06), new THREE.MeshBasicMaterial({ map }));
  sign.position.set(c, 1.4, r - 0.46);
  group.add(sign);
}

function addTreasure(group, solid, [r, c], color) {
  solid.add(new THREE.CylinderGeometry(0.36, 0.42, 0.08, 32), color("cap"), c, 0.08, r);
  solid.add(new THREE.TorusGeometry(0.36, 0.02, 8, 36), color("trim"), c, 0.125, r, { rotation: [Math.PI / 2, 0, 0] });

  const treasure = new THREE.Group(); // hazine alınınca gizlenen her şey
  treasure.position.set(c, 0, r);
  const gold = standard(color("treasure"), { emissive: "#C07A08", emissiveIntensity: 0.4, metalness: 0.2, roughness: 0.2, flatShading: true });
  const gem = new THREE.Group();
  gem.position.y = 0.5;
  const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.2, 0.09, 8), gold);
  crown.position.y = 0.1;
  const point = new THREE.Mesh(new THREE.ConeGeometry(0.2, 0.24, 8), gold);
  point.position.y = -0.065;
  point.rotation.x = Math.PI;
  for (const part of [crown, point]) part.castShadow = true;
  gem.add(crown, point);
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.34, 1.5, 32, 1, true), beamMaterial("#FFD769", 0.32));
  shaft.rotation.x = Math.PI;
  shaft.position.y = 0.85;
  const light = new THREE.PointLight("#FFC94D", 1.5, 2.8, 1.5);
  // Işık gruba değil müzeye eklenir: gizlenseydi ışık sayısı değişir, tüm malzemeler yeniden derlenirdi.
  light.position.set(c, 0.9, r);
  group.add(light);
  treasure.add(gem, shaft);
  Object.assign(treasure.userData, { gem, light, lightIntensity: light.intensity });
  group.add(treasure);
  return treasure;
}
