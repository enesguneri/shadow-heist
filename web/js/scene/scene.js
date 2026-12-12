// İzometrik 3D sahne (Three.js). Sahne hiçbir oyun kuralı hesaplamaz: sunucudan gelen haritayı ve
// kareleri olduğu gibi çizer ("dürüst görselleştirme ilkesi"). Koordinatlar: x = sütun, z = satır.
// 4b-1: hareket, renk, ısı haritası ve ok geçişleri. Geçişler yalnızca görüntüyü yumuşatır; hedef değer
// her zaman gelen karenin değeridir. Atlama ve kare ileri/geri anında çizilir (karar 4b.6).
// 4c: müze (museum.js) ve karakterler (characters.js). Süs ile bilgi ayrıdır: gardiyanın gördüğü yer boyalı
// karolardır (fenerin ışığı süstür), ısı haritası ışıktan etkilenmez.

import * as THREE from "../../vendor/three/three.module.js";
import { HEAT_COLORS, heatColor } from "../logic/heat.js";
import { fitFrame, headingFor, stride } from "../logic/museum.js";
import {
  ARROW_TURN_MS, COLOR_FADE_MS, HEAT_FADE_MS, Tween, isSingleStep, moveDuration, nearestAngle, pulse,
} from "../logic/tween.js";
import { makeGuard, makeThief, poseGuard, poseThief } from "./characters.js";
import { BACK_WALL_HEIGHT, FLOOR_TOP, buildMuseum } from "./museum.js";

const FACING_ANGLE = { NORTH: 0, EAST: -Math.PI / 2, SOUTH: Math.PI, WEST: Math.PI / 2 };
const ARROW_ANGLE = { UP: 0, LEFT: Math.PI / 2, DOWN: Math.PI, RIGHT: -Math.PI / 2 };
const ARROW_OPACITY = 0.85;
const ARROW_COLOR = "#E6E9EE";
const THIEF_TURN_MS = 120;
const FLOOR_PLANE = new THREE.Plane(new THREE.Vector3(0, 1, 0), -FLOOR_TOP);
const GLOW_PERIOD_MS = 900;
const EFFECT_MS = 1100; // Bölüm sonu efektinin süresi
// Zeminin üstündeki katmanlar, alttan üste. Halılar ve paspas da (en çok 0.06) bunların altında kalır.
const LAYER = { blob: 0.062, heat: 0.066, hatch: 0.07, vision: 0.074, arrow: 0.082, glow: 0.086, ring: 0.09 };
// Işık (karar 4b.3): tek düzey, aydınlık. Projeksiyon koyu tonları griye çeker; kaba bir taklitte koyu sahnede gölge
// hücreleri zeminle karıştı. Gölge hücresi oyunun bir bilgisi olduğu için sahne aydınlık tutuldu.
const SKY_LIGHT = 1.5;
const SUN_LIGHT = 2.1;
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

/** "Hareketi azalt" açıksa (karar 4b.7) her geçiş süresi 0 olur: değerler anında yerine konur. */
function ms(duration) {
  return reducedMotion.matches ? 0 : duration;
}

const rgb = (color) => [color.r, color.g, color.b];

function cssColor(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function hatchTexture() {
  // Ziyaret edilmemiş hücreler için taralı doku (karar 5.3): "değer 0" ile "bilinmiyor" karışmasın.
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 32;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "rgba(16, 20, 29, 0.55)"; // açık zeminde çizgiler seçilsin
  ctx.fillRect(0, 0, 32, 32);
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

/** 4e: karakterin altındaki yumuşak temas gölgesi. Güneşin gölgesine ek olarak figürü zemine oturtur. */
function contactShadow() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 64;
  const ctx = canvas.getContext("2d");
  const gradient = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
  gradient.addColorStop(0, "rgba(0, 0, 0, 0.42)");
  gradient.addColorStop(0.6, "rgba(0, 0, 0, 0.18)");
  gradient.addColorStop(1, "rgba(0, 0, 0, 0)");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 64, 64);
  const texture = new THREE.CanvasTexture(canvas);
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(0.62, 0.62).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false }),
  );
  mesh.position.y = LAYER.blob;
  return mesh;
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
  /** `bottomRoom`: kaidenin altında bırakılan pay; tek sahnede düğme çubuğu için, karşılaştırmada küçük (4e). */
  constructor(container, { onHoverCell, bottomRoom = 1.4 } = {}) {
    this.container = container;
    this.onHoverCell = onHoverCell;
    this.bottomRoom = bottomRoom;
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.prepend(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera();
    // Güneş: duvarların ve karakterlerin gölgesini düşürür. Konumu ve gölge kutusu haritaya göre setMap'te ayarlanır.
    this.sun = new THREE.DirectionalLight("#FFFFFF", SUN_LIGHT);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.bias = -0.0006;
    this.sun.shadow.normalBias = 0.02;
    this.sky = new THREE.HemisphereLight("#FFFFFF", "#FFFFFF", SKY_LIGHT);
    this.scene.add(this.sky, this.sun, this.sun.target);
    // Tüm görüş karoları tek malzemeyi paylaşır: renk geçişi bir kez hesaplanır.
    this.visionMat = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false });
    this.readColors();
    this.raycaster = new THREE.Raycaster();
    this.pointer = new THREE.Vector2();
    this.root = null;

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(container);
    const canvas = this.renderer.domElement;
    canvas.addEventListener("pointermove", (e) => this.hover(e));
    canvas.addEventListener("pointerleave", () => this.onHoverCell?.(null));
    this.setActive(true);
  }

  /** Görünmeyen sahne çizilmesin (Sprint 4e: karşılaştırmada beş sahne aynı sayfada). */
  setActive(active) {
    this.renderer.setAnimationLoop(active ? () => this.tick(performance.now()) : null);
  }

  /** Renkleri theme.css'teki değişkenlerden okur (açılışta ve tema değişince). */
  readColors() {
    this.renderer.setClearColor(cssColor("--stage"));
    this.sun.color.set(cssColor("--scene-sun"));
    this.sky.color.set(cssColor("--scene-sky"));
    this.sky.groundColor.set(cssColor("--scene-ground"));
    this.colors = {
      escaped: new THREE.Color(cssColor("--scene-exit")),
      vision: new THREE.Color(cssColor("--vision")),
      alarm: new THREE.Color(cssColor("--alarm")),
      explore: new THREE.Color(cssColor("--explore")),
      exploit: new THREE.Color(cssColor("--exploit")),
      heatMid: new THREE.Color(HEAT_COLORS.neutral),
    };
    this.visionMat.opacity = Number(cssColor("--vision-opacity")) || 0.5;
    this.visionTween = new Tween(rgb(this.colors.vision));
  }

  /**
   * Tema değişti (karar 4d.7): renkler yeniden okunur, müze yeni renklerle kurulur ve son kare ile ısı haritası
   * olduğu gibi yeniden çizilir. Karakterler kaymadan yerine konur.
   */
  setTheme() {
    this.readColors();
    if (!this.map) return;
    const [shown, heat] = [this.shown, this.heatArgs];
    this.setMap(this.map);
    if (shown) this.showFrame(shown.frame, shown.decision, null, shown.outcome);
    if (heat) this.setHeat(...heat);
  }

  /** Her ekran karesinde: geçişlerin o anki değerlerini uygular ve çizer. */
  tick(now) {
    if (this.root) {
      const { gem } = this.treasure.userData;
      gem.rotation.y = reducedMotion.matches ? 0 : now / 1400;
      gem.position.y = 0.5 + (reducedMotion.matches ? 0 : 0.04 * pulse(now, 2200));
      this.tickCharacters(now);
      this.visionMat.color.setRGB(...this.visionTween.value(now));
      this.tickGlow(now);
      this.tickEffect(now);
      for (const cell of this.cells.values()) this.tickCell(cell, now);
    }
    this.renderer.render(this.scene, this.camera);
  }

  /** Karakterlerin konumu, yönü ve yürüyüşü. Bacaklar yalnızca iki hücre arasında kayarken oynar. */
  tickCharacters(now) {
    const walk = (group, tween) => {
      const [x, z] = tween.value(now);
      group.position.set(x, 0, z);
      const moving = tween.from.some((v, i) => v !== tween.to[i]);
      return stride(moving ? tween.progress(now) : 1, this.strideSide);
    };
    const thief = walk(this.thief, this.thiefTween);
    const celebrating = this.outcome === "escaped" && this.effectProgress(now) < 1;
    const hop = celebrating ? 0.16 * Math.abs(Math.sin(now / 140)) : 0;
    this.thiefFigure.body.rotation.y = this.thiefTurn.value(now)[0];
    poseThief(this.thiefFigure, thief.swing, FLOOR_TOP + thief.lift + hop, this.outcome !== null && this.outcome !== "timeout");
    const guard = walk(this.guard, this.guardTween);
    this.guardFigure.body.rotation.y = this.guardTurn.value(now)[0];
    poseGuard(this.guardFigure, guard.swing, FLOOR_TOP + guard.lift);
  }

  effectProgress(now) {
    return this.effectStart === null ? 1 : Math.min(1, (now - this.effectStart) / EFFECT_MS);
  }

  /** Bölüm sonu efekti: hırsızın çevresinde genişleyip sönen halka (kaçış yeşil, yakalanma kırmızı). */
  tickEffect(now) {
    const p = this.effectProgress(now);
    this.effect.visible = p < 1;
    if (p >= 1) return;
    const scale = 0.5 + 2.2 * p;
    this.effect.scale.set(scale, 1, scale);
    this.effect.material.opacity = 0.9 * (1 - p);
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
    if (this.root) {
      this.scene.remove(this.root);
      // Three.js ekran kartındaki kaynakları kendiliğinden bırakmaz; bırakılmazsa her harita değişiminde birikirler.
      this.root.traverse((o) => {
        o.geometry?.dispose();
        if (!o.material || o.material === this.visionMat) return;
        if (!o.material.map?.userData.shared) o.material.map?.dispose(); // paylaşılan resim dokuları kalır
        o.material.alphaMap?.dispose();
        o.material.dispose();
      });
    }
    this.map = map;
    this.shown = this.heatArgs = null;
    const root = (this.root = new THREE.Group());
    const { group, treasure } = buildMuseum(map, (name) => cssColor(`--scene-${name}`));
    this.treasure = treasure;
    root.add(group);
    const flatGeo = new THREE.PlaneGeometry(0.96, 0.96).rotateX(-Math.PI / 2);
    const hatch = new THREE.MeshBasicMaterial({ map: hatchTexture(), transparent: true, depthWrite: false });
    const arrowGeo = arrowGeometry();
    const dotGeo = new THREE.CircleGeometry(0.09, 16).rotateX(-Math.PI / 2);
    // Oklar yalnızca ısı haritasının üstünde görünür; ısı renkleri iki temada aynı olduğundan okun rengi de sabit (açık).
    const arrowColor = ARROW_COLOR;
    // Okların her biri ayrı solup belirdiği için malzemeleri hücreye özel.
    const arrowMat = () => new THREE.MeshBasicMaterial({ color: arrowColor, transparent: true, opacity: 0, depthWrite: false });

    this.cells = new Map(); // "r,c" → hücrenin meshleri ve geçişleri
    map.rows.forEach((line, r) => {
      [...line].forEach((ch, c) => {
        if (ch === "#") return;
        // Isı katmanı ışıksız (MeshBasic): ekrandaki renk lejanttakiyle birebir aynı (karar 4b.2).
        const heat = new THREE.Mesh(flatGeo, new THREE.MeshBasicMaterial());
        heat.position.set(c, LAYER.heat, r);
        const vision = new THREE.Mesh(flatGeo, this.visionMat);
        vision.position.set(c, LAYER.vision, r);
        const hatchMesh = new THREE.Mesh(flatGeo, hatch);
        hatchMesh.position.set(c, LAYER.hatch, r);
        const arrow = new THREE.Mesh(arrowGeo, arrowMat());
        arrow.position.set(c, LAYER.arrow, r);
        const dot = new THREE.Mesh(dotGeo, arrowMat());
        dot.position.set(c, LAYER.arrow, r);
        for (const m of [heat, vision, hatchMesh, arrow, dot]) m.visible = false;
        root.add(heat, vision, hatchMesh, arrow, dot);
        this.cells.set(`${r},${c}`, {
          heat, vision, hatch: hatchMesh, arrow, dot,
          heatTween: new Tween(rgb(this.colors.heatMid)), heatValue: null,
          turn: new Tween([0]), arrowFade: new Tween([0]), dotFade: new Tween([0]),
        });
      });
    });

    this.thief = new THREE.Group();
    this.thiefFigure = makeThief();
    this.thief.add(this.thiefFigure.body);
    this.ringMat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
    this.ring = new THREE.Mesh(new THREE.RingGeometry(0.33, 0.41, 40).rotateX(-Math.PI / 2), this.ringMat);
    this.ring.position.y = LAYER.ring;
    this.thief.add(this.ring);
    this.glow = new THREE.Mesh(
      new THREE.PlaneGeometry(1.5, 1.5).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({
        map: glowTexture(), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        color: this.colors.explore,
      }),
    );
    this.glow.position.y = LAYER.glow;
    this.glow.visible = false;
    this.thief.add(this.glow);
    this.effect = new THREE.Mesh(
      new THREE.RingGeometry(0.36, 0.5, 48).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }),
    );
    this.effect.position.y = LAYER.ring;
    this.thief.add(this.effect, contactShadow());
    root.add(this.thief);

    this.guard = new THREE.Group();
    this.guardFigure = makeGuard();
    this.guard.add(this.guardFigure.body, this.guardFigure.alert, contactShadow());
    root.add(this.guard);

    this.thief.visible = this.guard.visible = false;
    this.thiefTween = new Tween([0, 0]);
    this.guardTween = new Tween([0, 0]);
    this.guardTurn = new Tween([0]);
    this.thiefTurn = new Tween([Math.PI]);
    this.strideSide = 1;
    this.outcome = this.effectStart = null;
    this.effect.visible = this.guardFigure.alert.visible = false;
    this.setCarrying(false);
    this.lastThief = this.lastGuard = null;
    this.placeSun(map);
    this.scene.add(root);
    this.resize();
  }

  /**
   * Bir kareyi çizer. `decision`: bu karede verilecek karar (keşif halkası için) ya da null.
   * `motion`: oynatma sırasında bir sonraki kareye geçiliyorsa `{ stepMs }` (adım aralığı); atlama ve
   * kare ileri/geri için null → karakterler anında yerine konur (karar 4b.6).
   * `outcome`: bölümün son karesindeyse sonucu ("escaped", "caught", …), değilse null.
   */
  showFrame(frame, decision, motion = null, outcome = null) {
    if (!this.map) return;
    this.shown = { frame, decision, outcome };
    const now = performance.now();
    const move = motion ? ms(moveDuration(motion.stepMs)) : 0;
    this.thief.visible = true;
    this.moveTo(this.thiefTween, this.lastThief, frame.thief, now, move);
    this.lastThief = frame.thief;
    const heading = frame.step === 0 ? Math.PI : headingFor(frame.executed_action); // Başta kapıya sırtı dönük
    if (heading !== null) {
      this.thiefTurn.retarget([nearestAngle(this.thiefTurn.value(now)[0], heading)], now, Math.min(move, THIEF_TURN_MS));
    }
    if (motion) this.strideSide = -this.strideSide; // Her adımda öbür bacak öne
    this.setCarrying(frame.has_item);
    this.outcome = outcome;
    this.effectStart = outcome && outcome !== "timeout" && motion && !reducedMotion.matches ? now : null;
    this.effect.material.color.copy(outcome === "escaped" ? this.colors.escaped : this.colors.alarm);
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
    this.guardFigure.alert.visible = frame.guard?.mode === "INVESTIGATE";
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

  /** Hazine hırsızda mı: yerdeki mücevher ve ışığı söner, sırtında çuval belirir. */
  setCarrying(carrying) {
    this.thiefFigure.sack.visible = carrying;
    this.treasure.visible = !carrying;
    const { light, lightIntensity } = this.treasure.userData;
    light.intensity = carrying ? 0 : lightIntensity;
  }

  /** Karakterleri ve görüş alanını gizler (bölüm yüklenirken ya da yüklenemediğinde). */
  clearFrame() {
    if (!this.map) return;
    this.thief.visible = this.guard.visible = false;
    this.shown = null;
    this.lastThief = this.lastGuard = null; // Sonraki kare yeni bir bölümün başı: kayma yok
    this.outcome = this.effectStart = null;
    this.setCarrying(false);
    for (const cell of this.cells.values()) cell.vision.visible = false;
  }

  /**
   * Isı haritası ve politika okları. `phase`: sunucudaki PhaseMap ya da null (kapalı).
   * Her karede yeniden çağrılır; yalnızca değişen hücrelerde geçiş başlar.
   */
  setHeat(phase, showArrows) {
    if (!this.map) return;
    this.heat = phase;
    this.heatArgs = [phase, showArrows];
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

  /** Güneşi kameranın arkasına, yukarıya koyar (arka duvarlar haritayı gölgelemesin); gölge kutusu haritayı kaplar. */
  placeSun(map) {
    const cx = (map.width - 1) / 2;
    const cz = (map.height - 1) / 2;
    const half = Math.max(map.width, map.height) * 0.85;
    this.sun.position.set(cx - 6.5, 13, cz + 4.5);
    this.sun.target.position.set(cx, 0, cz);
    Object.assign(this.sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 0.5, far: 40 });
    this.sun.shadow.camera.updateProjectionMatrix();
  }

  hover(event) {
    if (!this.cells || !this.onHoverCell) return;
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.pointer.set(((event.clientX - rect.left) / rect.width) * 2 - 1, -((event.clientY - rect.top) / rect.height) * 2 + 1);
    this.raycaster.setFromCamera(this.pointer, this.camera);
    const point = this.raycaster.ray.intersectPlane(FLOOR_PLANE, new THREE.Vector3());
    const cell = point ? [Math.round(point.z), Math.round(point.x)] : null;
    const known = cell !== null && this.cells.has(cell.join());
    this.onHoverCell(known ? { cell, x: event.clientX - rect.left, y: event.clientY - rect.top } : null);
  }

  resize() {
    const w = this.container.clientWidth;
    const h = this.container.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    if (!this.map) return;
    const { width, height } = this.map;
    const [cx, cz] = [(width - 1) / 2, (height - 1) / 2];
    // Kamera güneybatıdan, yukarıdan bakar: sütunlar sağa, satırlar izleyiciye doğru artar.
    this.camera.position.set(cx - 7, 12, cz + 10);
    this.camera.lookAt(cx, 0, cz);
    this.camera.updateMatrixWorld();
    // Müzenin kaidesini ve arka duvarlarını tam sığdıran çerçeve.
    const corners = [];
    for (const x of [-0.13, width - 0.87]) {
      for (const z of [-0.13, height - 0.87]) {
        const back = z < 0 || x > 0; // yüksek duvarlar kuzeyde ve doğuda
        for (const y of [-this.bottomRoom, back ? BACK_WALL_HEIGHT + 0.1 : 0.3]) { // altta düğme çubuğuna pay
          const p = new THREE.Vector3(x, y, z).applyMatrix4(this.camera.matrixWorldInverse);
          corners.push([p.x, p.y]);
        }
      }
    }
    Object.assign(this.camera, fitFrame(corners, w / h), { near: -100, far: 100 });
    this.camera.updateProjectionMatrix();
  }
}

/** Saydamlık geçişi: hedef değişmediyse süren geçişe dokunmaz. */
function fade(tween, opacity, now) {
  if (!tween.targets([opacity])) tween.retarget([opacity], now, ms(ARROW_TURN_MS));
}
