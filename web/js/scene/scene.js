// İzometrik 3D sahne (Three.js). Sahne hiçbir oyun kuralı hesaplamaz: sunucudan gelen haritayı ve
// kareleri olduğu gibi çizer ("dürüst görselleştirme ilkesi"). Koordinatlar: x = sütun, z = satır.
// 4b-1: hareket, renk, ısı haritası ve ok geçişleri. Geçişler yalnızca görüntüyü yumuşatır; hedef değer
// her zaman gelen karenin değeridir. Atlama ve kare ileri/geri anında çizilir (karar 4b.6).
// 4b-2: duvarlar ve karakterler gölge düşürür; karakterler ve hazine hafifçe kendi ışığını yayar.

import * as THREE from "../../vendor/three/three.module.js";
import { HEAT_COLORS, heatColor } from "../logic/heat.js";
import {
  ARROW_TURN_MS, COLOR_FADE_MS, HEAT_FADE_MS, Tween, isSingleStep, moveDuration, nearestAngle, pulse,
} from "../logic/tween.js";

const WALL_HEIGHT = 0.55;
const FACING_ANGLE = { NORTH: 0, EAST: -Math.PI / 2, SOUTH: Math.PI, WEST: Math.PI / 2 };
const ARROW_ANGLE = { UP: 0, LEFT: Math.PI / 2, DOWN: Math.PI, RIGHT: -Math.PI / 2 };
const ARROW_OPACITY = 0.85;
const GLOW_PERIOD_MS = 900;
// Işık (4b-2, karar 4b.3): tek düzey, aydınlık; fener yok. Projeksiyon koyu tonları griye çeker; kaba bir taklitte koyu
// sahnede gölge hücreleri zeminle karıştı. Gölge hücresi oyunun bir bilgisi olduğu için sahne aydınlık tutuldu.
const AMBIENT_LIGHT = 0.9;
const SUN_LIGHT = 1.8;
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

/** "Hareketi azalt" açıksa (karar 4b.7) her geçiş süresi 0 olur: değerler anında yerine konur. */
function ms(duration) {
  return reducedMotion.matches ? 0 : duration;
}

const rgb = (color) => [color.r, color.g, color.b];

/** Mesh gölge düşürsün / alsın. */
function shadows(mesh, cast, receive) {
  mesh.castShadow = cast;
  mesh.receiveShadow = receive;
  return mesh;
}

function cssColor(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function hatchTexture() {
  // Ziyaret edilmemiş hücreler için taralı doku (karar 5.3): "değer 0" ile "bilinmiyor" karışmasın.
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 32;
  const ctx = canvas.getContext("2d");
  ctx.strokeStyle = "rgba(160, 172, 190, 0.55)";
  ctx.lineWidth = 2;
  for (let i = -32; i < 64; i += 8) {
    ctx.beginPath();
    ctx.moveTo(i, 32);
    ctx.lineTo(i + 32, 0);
    ctx.stroke();
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function arrowGeometry() {
  const shape = new THREE.Shape();
  shape.moveTo(0, 0.3);
  shape.lineTo(0.17, 0.02);
  shape.lineTo(0.06, 0.02);
  shape.lineTo(0.06, -0.26);
  shape.lineTo(-0.06, -0.26);
  shape.lineTo(-0.06, 0.02);
  shape.lineTo(-0.17, 0.02);
  shape.closePath();
  // Şekil XY düzleminde çizilir; zemine yatırılır. "Yukarı" (+Y) → kuzey (−Z).
  return new THREE.ShapeGeometry(shape).rotateX(-Math.PI / 2);
}

function glowTexture() {
  // Keşif parlaması (karar 4b.5): bloom yerine ortası parlak, kenara doğru sönen yarı saydam bir disk.
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 64;
  const ctx = canvas.getContext("2d");
  const gradient = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
  gradient.addColorStop(0, "rgba(255, 255, 255, 1)");
  gradient.addColorStop(0.45, "rgba(255, 255, 255, 0.45)");
  gradient.addColorStop(1, "rgba(255, 255, 255, 0)");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 64, 64);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

export class Scene {
  constructor(container, { onHoverCell } = {}) {
    this.container = container;
    this.onHoverCell = onHoverCell;
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setClearColor(cssColor("--bg"));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.prepend(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera();
    // Güneş: duvarların ve karakterlerin gölgesini düşürür. Konumu ve gölge kutusu haritaya göre setMap'te ayarlanır.
    this.sun = new THREE.DirectionalLight(0xffffff, SUN_LIGHT);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(1024, 1024);
    this.sun.shadow.bias = -0.0005;
    this.scene.add(new THREE.AmbientLight(0xffffff, AMBIENT_LIGHT), this.sun, this.sun.target);

    this.colors = {
      floor: new THREE.Color(cssColor("--scene-floor")),
      shadow: new THREE.Color(cssColor("--scene-shadow")),
      exit: new THREE.Color(cssColor("--scene-exit")),
      vision: new THREE.Color(cssColor("--vision")),
      alarm: new THREE.Color(cssColor("--alarm")),
      explore: new THREE.Color(cssColor("--explore")),
      exploit: new THREE.Color(cssColor("--exploit")),
      heatMid: new THREE.Color(HEAT_COLORS.neutral),
    };
    // Tüm görüş karoları ve gardiyanın burnu tek malzemeyi paylaşır: renk geçişi bir kez hesaplanır.
    this.visionMat = new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.42, depthWrite: false });
    this.visionTween = new Tween(rgb(this.colors.vision));
    this.raycaster = new THREE.Raycaster();
    this.pointer = new THREE.Vector2();
    this.root = null;

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(container);
    const canvas = this.renderer.domElement;
    canvas.addEventListener("pointermove", (e) => this.hover(e));
    canvas.addEventListener("pointerleave", () => this.onHoverCell?.(null));
    this.renderer.setAnimationLoop(() => this.tick(performance.now()));
  }

  /** Her ekran karesinde: geçişlerin o anki değerlerini uygular ve çizer. */
  tick(now) {
    if (this.root) {
      this.treasure.rotation.y = reducedMotion.matches ? 0 : now / 1400;
      const [tx, tz] = this.thiefTween.value(now);
      this.thief.position.set(tx, 0, tz);
      const [gx, gz] = this.guardTween.value(now);
      this.guard.position.set(gx, 0, gz);
      this.guard.rotation.y = this.guardTurn.value(now)[0];
      this.visionMat.color.setRGB(...this.visionTween.value(now));
      this.tickGlow(now);
      for (const cell of this.cells.values()) this.tickCell(cell, now);
    }
    this.renderer.render(this.scene, this.camera);
  }

  tickGlow(now) {
    if (!this.glow.visible) return;
    const p = reducedMotion.matches ? 0.5 : pulse(now, GLOW_PERIOD_MS);
    this.glow.material.opacity = 0.25 + 0.4 * p;
    const scale = 1 + 0.08 * p;
    this.ring.scale.set(scale, 1, scale);
  }

  tickCell(cell, now) {
    if (cell.heat.visible) cell.heat.material.color.setRGB(...cell.heatTween.value(now));
    cell.arrow.rotation.y = cell.turn.value(now)[0];
    for (const [mesh, tween] of [[cell.arrow, cell.arrowFade], [cell.dot, cell.dotFade]]) {
      const opacity = tween.value(now)[0];
      mesh.material.opacity = opacity;
      mesh.visible = opacity > 0.01; // Solarak kaybolan ok, tamamen sönünce gizlenir
    }
  }

  /** Haritayı (sunucudaki MapView) baştan kurar. */
  setMap(map) {
    if (this.root) this.scene.remove(this.root);
    this.map = map;
    const root = (this.root = new THREE.Group());
    const lambert = (color) => new THREE.MeshLambertMaterial({ color });
    // Karakterler ve hazine karanlık sahnede de seçilebilsin diye kendi renklerinde hafif ışık yayar.
    const glowing = (color) => new THREE.MeshLambertMaterial({ color, emissive: color, emissiveIntensity: 0.35 });
    const tileGeo = new THREE.BoxGeometry(0.96, 0.08, 0.96);
    const wallGeo = new THREE.BoxGeometry(1, WALL_HEIGHT, 1);
    const flatGeo = new THREE.PlaneGeometry(0.96, 0.96).rotateX(-Math.PI / 2);
    const wallMat = lambert(cssColor("--scene-wall"));
    const hatch = new THREE.MeshBasicMaterial({ map: hatchTexture(), transparent: true, depthWrite: false });
    const arrowGeo = arrowGeometry();
    const dotGeo = new THREE.CircleGeometry(0.09, 16).rotateX(-Math.PI / 2);
    const arrowColor = cssColor("--text");
    // Okların her biri ayrı solup belirdiği için malzemeleri hücreye özel.
    const arrowMat = () => new THREE.MeshBasicMaterial({ color: arrowColor, transparent: true, opacity: 0, depthWrite: false });

    this.cells = new Map(); // "r,c" → hücrenin meshleri ve geçişleri
    map.rows.forEach((line, r) => {
      [...line].forEach((ch, c) => {
        if (ch === "#") {
          const wall = shadows(new THREE.Mesh(wallGeo, wallMat), true, true);
          wall.position.set(c, WALL_HEIGHT / 2, r);
          root.add(wall);
          return;
        }
        const isExit = r === map.start[0] && c === map.start[1];
        const base = isExit ? this.colors.exit : ch === "~" ? this.colors.shadow : this.colors.floor;
        const tile = shadows(new THREE.Mesh(tileGeo, lambert(base.clone())), false, true);
        tile.position.set(c, 0, r);
        tile.userData.cell = [r, c];
        // Isı katmanı ışıksız (MeshBasic): ekrandaki renk lejanttakiyle birebir aynı (karar 4b.2).
        const heat = new THREE.Mesh(flatGeo, new THREE.MeshBasicMaterial());
        heat.position.set(c, 0.043, r);
        const vision = new THREE.Mesh(flatGeo, this.visionMat);
        vision.position.set(c, 0.05, r);
        const hatchMesh = new THREE.Mesh(flatGeo, hatch);
        hatchMesh.position.set(c, 0.047, r);
        const arrow = new THREE.Mesh(arrowGeo, arrowMat());
        arrow.position.set(c, 0.06, r);
        const dot = new THREE.Mesh(dotGeo, arrowMat());
        dot.position.set(c, 0.06, r);
        for (const m of [heat, vision, hatchMesh, arrow, dot]) m.visible = false;
        root.add(tile, heat, vision, hatchMesh, arrow, dot);
        this.cells.set(`${r},${c}`, {
          tile, heat, vision, hatch: hatchMesh, arrow, dot,
          heatTween: new Tween(rgb(this.colors.heatMid)), heatValue: null,
          turn: new Tween([0]), arrowFade: new Tween([0]), dotFade: new Tween([0]),
        });
      });
    });

    // Çıkış: giriş hücresinin arkasında alçak bir çerçeve
    const exitFrame = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.5, 0.08), lambert(cssColor("--scene-exit")));
    exitFrame.position.set(map.start[1], 0.25, map.start[0] - 0.46);
    root.add(exitFrame);

    this.treasure = shadows(new THREE.Mesh(new THREE.OctahedronGeometry(0.22), glowing(cssColor("--scene-treasure"))), true, false);
    this.treasure.position.set(map.treasure[1], 0.42, map.treasure[0]);
    root.add(this.treasure);

    this.thief = new THREE.Group();
    this.thief.add(shadows(new THREE.Mesh(new THREE.CapsuleGeometry(0.2, 0.34, 4, 12), glowing(cssColor("--scene-thief"))), true, false));
    this.thief.children[0].position.y = 0.42;
    this.carried = new THREE.Mesh(new THREE.OctahedronGeometry(0.11), glowing(cssColor("--scene-treasure")));
    this.carried.position.y = 0.92;
    this.thief.add(this.carried);
    this.ringMat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
    this.ring = new THREE.Mesh(new THREE.RingGeometry(0.33, 0.41, 40).rotateX(-Math.PI / 2), this.ringMat);
    this.ring.position.y = 0.065;
    this.thief.add(this.ring);
    this.glow = new THREE.Mesh(
      new THREE.PlaneGeometry(1.5, 1.5).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({
        map: glowTexture(), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        color: this.colors.explore,
      }),
    );
    this.glow.position.y = 0.062;
    this.glow.visible = false;
    this.thief.add(this.glow);
    root.add(this.thief);

    this.guard = new THREE.Group();
    this.guard.add(shadows(new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.27, 0.72, 20), glowing(cssColor("--scene-guard"))), true, false));
    this.guard.children[0].position.y = 0.4;
    this.guardNose = new THREE.Mesh(new THREE.ConeGeometry(0.1, 0.24, 12), this.visionMat);
    this.guardNose.rotation.x = -Math.PI / 2; // koni −Z'ye (kuzeye) baksın
    this.guardNose.position.set(0, 0.56, -0.3);
    this.guard.add(this.guardNose);
    root.add(this.guard);

    this.thief.visible = this.guard.visible = false;
    this.thiefTween = new Tween([0, 0]);
    this.guardTween = new Tween([0, 0]);
    this.guardTurn = new Tween([0]);
    this.lastThief = this.lastGuard = null;
    this.placeSun(map);
    this.scene.add(root);
    this.resize();
  }

  /**
   * Bir kareyi çizer. `decision`: bu karede verilecek karar (keşif halkası için) ya da null.
   * `motion`: oynatma sırasında bir sonraki kareye geçiliyorsa `{ stepMs }` (adım aralığı); atlama ve
   * kare ileri/geri için null → karakterler anında yerine konur (karar 4b.6).
   */
  showFrame(frame, decision, motion = null) {
    if (!this.map) return;
    const now = performance.now();
    const move = motion ? ms(moveDuration(motion.stepMs)) : 0;
    this.thief.visible = true;
    this.moveTo(this.thiefTween, this.lastThief, frame.thief, now, move);
    this.lastThief = frame.thief;
    this.carried.visible = frame.has_item;
    this.treasure.visible = !frame.has_item;
    this.ring.visible = decision !== null;
    this.glow.visible = decision?.explored === true;
    this.ring.scale.set(1, 1, 1);
    if (decision) this.ringMat.color.copy(decision.explored ? this.colors.explore : this.colors.exploit);

    const visible = new Set(frame.vision.map(([r, c]) => `${r},${c}`));
    for (const [key, cell] of this.cells) cell.vision.visible = visible.has(key);
    const visionColor = frame.guard?.mode === "INVESTIGATE" ? this.colors.alarm : this.colors.vision;
    if (!this.visionTween.targets(rgb(visionColor))) {
      this.visionTween.retarget(rgb(visionColor), now, motion ? ms(COLOR_FADE_MS) : 0);
    }

    this.guard.visible = frame.guard !== null;
    if (frame.guard) {
      const moved = this.moveTo(this.guardTween, this.lastGuard, frame.guard.position, now, move);
      const angle = FACING_ANGLE[frame.guard.facing];
      const current = this.guardTurn.value(now)[0];
      this.guardTurn.retarget([nearestAngle(current, angle)], now, moved ? move : 0);
      this.lastGuard = frame.guard.position;
    } else {
      this.lastGuard = null;
    }
  }

  /** Karakteri yeni hücreye götürür; tek adımlık değilse (yeni bölüm) anında koyar. Kayarak gittiyse true. */
  moveTo(tween, from, cell, now, duration) {
    const target = [cell[1], cell[0]];
    const slide = duration > 0 && isSingleStep(from, cell);
    tween.retarget(target, now, slide ? duration : 0);
    return slide;
  }

  /** Karakterleri ve görüş alanını gizler (bölüm yüklenirken ya da yüklenemediğinde). */
  clearFrame() {
    if (!this.map) return;
    this.thief.visible = this.guard.visible = false;
    this.lastThief = this.lastGuard = null; // Sonraki kare yeni bir bölümün başı: kayma yok
    this.treasure.visible = true;
    for (const cell of this.cells.values()) cell.vision.visible = false;
  }

  /**
   * Isı haritası ve politika okları. `phase`: sunucudaki PhaseMap ya da null (kapalı).
   * Her karede yeniden çağrılır; yalnızca değişen hücrelerde geçiş başlar.
   */
  setHeat(phase, showArrows) {
    if (!this.map) return;
    this.heat = phase;
    const now = performance.now();
    for (const [key, cell] of this.cells) {
      const [r, c] = key.split(",").map(Number);
      const value = phase ? phase.value[r][c] : null;
      this.setCellHeat(cell, value, now);
      cell.hatch.visible = phase !== null && value === null;
      const action = phase ? phase.policy[r][c] : null;
      const arrow = showArrows && action !== null && action !== "WAIT";
      const dot = showArrows && action === "WAIT";
      fade(cell.arrowFade, arrow ? ARROW_OPACITY : 0, now);
      fade(cell.dotFade, dot ? ARROW_OPACITY : 0, now);
      if (arrow) {
        // Yeni beliren ok doğrudan yönüne konur; zaten görünen ok dönerek yeni yönüne geçer.
        const current = cell.turn.value(now)[0];
        const angle = nearestAngle(current, ARROW_ANGLE[action]);
        if (!cell.turn.targets([angle], 1e-6)) cell.turn.retarget([angle], now, cell.arrow.visible ? ms(ARROW_TURN_MS) : 0);
      }
    }
  }

  /** Hücrenin ısı rengi. Bilinmeyen hücrede katman gizlenir (taralı doku görünür); yeni değer nötr renkten başlayarak belirir. */
  setCellHeat(cell, value, now) {
    if (value === cell.heatValue) return;
    const known = value !== null && value !== undefined;
    if (!known) {
      cell.heat.visible = false;
    } else {
      if (!cell.heat.visible) cell.heatTween.snap(rgb(this.colors.heatMid));
      cell.heat.visible = true;
      cell.heatTween.retarget(rgb(new THREE.Color(heatColor(value))), now, ms(HEAT_FADE_MS));
    }
    cell.heatValue = known ? value : null;
  }

  /** Güneşi haritanın kuzeybatısına koyar; gölge kutusu haritayı tam kaplar. */
  placeSun(map) {
    const cx = (map.width - 1) / 2;
    const cz = (map.height - 1) / 2;
    const half = Math.max(map.width, map.height) * 0.75;
    this.sun.position.set(cx - 5, 12, cz - 3);
    this.sun.target.position.set(cx, 0, cz);
    Object.assign(this.sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 0.5, far: 40 });
    this.sun.shadow.camera.updateProjectionMatrix();
  }

  hover(event) {
    if (!this.cells || !this.onHoverCell) return;
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.pointer.set(((event.clientX - rect.left) / rect.width) * 2 - 1, -((event.clientY - rect.top) / rect.height) * 2 + 1);
    this.raycaster.setFromCamera(this.pointer, this.camera);
    const tiles = [...this.cells.values()].map((c) => c.tile);
    const hit = this.raycaster.intersectObjects(tiles, false)[0];
    this.onHoverCell(hit ? { cell: hit.object.userData.cell, x: event.clientX - rect.left, y: event.clientY - rect.top } : null);
  }

  resize() {
    const w = this.container.clientWidth;
    const h = this.container.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    const size = this.map ? Math.max(this.map.width, this.map.height) : 8;
    const cx = this.map ? (this.map.width - 1) / 2 : 0;
    const cz = this.map ? (this.map.height - 1) / 2 : 0;
    // Kamera güneybatıdan, yukarıdan bakar: sütunlar sağa, satırlar izleyiciye doğru artar.
    this.camera.position.set(cx - 7, 12, cz + 10);
    this.camera.lookAt(cx, 0, cz);
    const aspect = w / h;
    const half = size * 0.56;
    Object.assign(this.camera, {
      left: -half * Math.max(1, aspect), right: half * Math.max(1, aspect),
      top: half / Math.min(1, aspect), bottom: -half / Math.min(1, aspect), near: -100, far: 100,
    });
    this.camera.updateProjectionMatrix();
  }
}

/** Saydamlık geçişi: hedef değişmediyse süren geçişe dokunmaz. */
function fade(tween, opacity, now) {
  if (!tween.targets([opacity])) tween.retarget([opacity], now, ms(ARROW_TURN_MS));
}
