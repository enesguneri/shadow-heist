// İzometrik 3D sahne (Three.js). Sahne hiçbir oyun kuralı hesaplamaz: sunucudan gelen haritayı ve
// kareleri olduğu gibi çizer ("dürüst görselleştirme ilkesi"). Koordinatlar: x = sütun, z = satır.
// 4a seviyesi: basit geometriler, düz ışık. Fener ışığı, gölgeler ve yumuşak geçişler Sprint 4b'de.

import * as THREE from "../../vendor/three/three.module.js";
import { heatColor } from "../logic/heat.js";

const WALL_HEIGHT = 0.55;
const FACING_ANGLE = { NORTH: 0, EAST: -Math.PI / 2, SOUTH: Math.PI, WEST: Math.PI / 2 };
const ARROW_ANGLE = { UP: 0, LEFT: Math.PI / 2, DOWN: Math.PI, RIGHT: -Math.PI / 2 };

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

export class Scene {
  constructor(container, { onHoverCell } = {}) {
    this.container = container;
    this.onHoverCell = onHoverCell;
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setClearColor(cssColor("--bg"));
    container.prepend(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera();
    this.scene.add(new THREE.AmbientLight(0xffffff, 0.55));
    const sun = new THREE.DirectionalLight(0xffffff, 1.4);
    sun.position.set(-4, 12, 6);
    this.scene.add(sun);

    this.colors = {
      floor: new THREE.Color(cssColor("--scene-floor")),
      shadow: new THREE.Color(cssColor("--scene-shadow")),
      exit: new THREE.Color(cssColor("--scene-exit")),
      vision: new THREE.Color(cssColor("--vision")),
      alarm: new THREE.Color(cssColor("--alarm")),
      explore: new THREE.Color(cssColor("--explore")),
      exploit: new THREE.Color(cssColor("--exploit")),
    };
    this.raycaster = new THREE.Raycaster();
    this.pointer = new THREE.Vector2();
    this.root = null;

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(container);
    const canvas = this.renderer.domElement;
    canvas.addEventListener("pointermove", (e) => this.hover(e));
    canvas.addEventListener("pointerleave", () => this.onHoverCell?.(null));
    this.renderer.setAnimationLoop((t) => {
      if (this.treasure) this.treasure.rotation.y = t / 1400;
      this.renderer.render(this.scene, this.camera);
    });
  }

  /** Haritayı (sunucudaki MapView) baştan kurar. */
  setMap(map) {
    if (this.root) this.scene.remove(this.root);
    this.map = map;
    const root = (this.root = new THREE.Group());
    const lambert = (color) => new THREE.MeshLambertMaterial({ color });
    const tileGeo = new THREE.BoxGeometry(0.96, 0.08, 0.96);
    const wallGeo = new THREE.BoxGeometry(1, WALL_HEIGHT, 1);
    const flatGeo = new THREE.PlaneGeometry(0.96, 0.96).rotateX(-Math.PI / 2);
    const wallMat = lambert(cssColor("--scene-wall"));
    const hatch = new THREE.MeshBasicMaterial({ map: hatchTexture(), transparent: true, depthWrite: false });
    const arrowGeo = arrowGeometry();
    const dotGeo = new THREE.CircleGeometry(0.09, 16).rotateX(-Math.PI / 2);
    const arrowMat = new THREE.MeshBasicMaterial({ color: cssColor("--text"), transparent: true, opacity: 0.85 });

    this.cells = new Map(); // "r,c" → { tile, base, vision, hatch, arrow, dot }
    map.rows.forEach((line, r) => {
      [...line].forEach((ch, c) => {
        if (ch === "#") {
          const wall = new THREE.Mesh(wallGeo, wallMat);
          wall.position.set(c, WALL_HEIGHT / 2, r);
          root.add(wall);
          return;
        }
        const isExit = r === map.start[0] && c === map.start[1];
        const base = isExit ? this.colors.exit : ch === "~" ? this.colors.shadow : this.colors.floor;
        const tile = new THREE.Mesh(tileGeo, lambert(base.clone()));
        tile.position.set(c, 0, r);
        tile.userData.cell = [r, c];
        const vision = new THREE.Mesh(flatGeo, new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.42, depthWrite: false }));
        vision.position.set(c, 0.05, r);
        const hatchMesh = new THREE.Mesh(flatGeo, hatch);
        hatchMesh.position.set(c, 0.047, r);
        const arrow = new THREE.Mesh(arrowGeo, arrowMat);
        arrow.position.set(c, 0.06, r);
        const dot = new THREE.Mesh(dotGeo, arrowMat);
        dot.position.set(c, 0.06, r);
        for (const m of [vision, hatchMesh, arrow, dot]) m.visible = false;
        root.add(tile, vision, hatchMesh, arrow, dot);
        this.cells.set(`${r},${c}`, { tile, base, vision, hatch: hatchMesh, arrow, dot });
      });
    });

    // Çıkış: giriş hücresinin arkasında alçak bir çerçeve
    const exitFrame = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.5, 0.08), lambert(cssColor("--scene-exit")));
    exitFrame.position.set(map.start[1], 0.25, map.start[0] - 0.46);
    root.add(exitFrame);

    this.treasure = new THREE.Mesh(new THREE.OctahedronGeometry(0.22), lambert(cssColor("--scene-treasure")));
    this.treasure.position.set(map.treasure[1], 0.42, map.treasure[0]);
    root.add(this.treasure);

    this.thief = new THREE.Group();
    this.thief.add(new THREE.Mesh(new THREE.CapsuleGeometry(0.2, 0.34, 4, 12), lambert(cssColor("--scene-thief"))));
    this.thief.children[0].position.y = 0.42;
    this.carried = new THREE.Mesh(new THREE.OctahedronGeometry(0.11), lambert(cssColor("--scene-treasure")));
    this.carried.position.y = 0.92;
    this.thief.add(this.carried);
    this.ringMat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
    this.ring = new THREE.Mesh(new THREE.RingGeometry(0.33, 0.41, 40).rotateX(-Math.PI / 2), this.ringMat);
    this.ring.position.y = 0.065;
    this.thief.add(this.ring);
    root.add(this.thief);

    this.guard = new THREE.Group();
    this.guard.add(new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.27, 0.72, 20), lambert(cssColor("--scene-guard"))));
    this.guard.children[0].position.y = 0.4;
    this.guardNose = new THREE.Mesh(new THREE.ConeGeometry(0.1, 0.24, 12), lambert(cssColor("--vision")));
    this.guardNose.rotation.x = -Math.PI / 2; // koni −Z'ye (kuzeye) baksın
    this.guardNose.position.set(0, 0.56, -0.3);
    this.guard.add(this.guardNose);
    root.add(this.guard);

    this.thief.visible = this.guard.visible = false;
    this.scene.add(root);
    this.resize();
  }

  /** Bir kareyi çizer. `decision`: bu karede verilecek karar (keşif halkası için) ya da null. */
  showFrame(frame, decision) {
    if (!this.map) return;
    this.thief.visible = true;
    this.thief.position.set(frame.thief[1], 0, frame.thief[0]);
    this.carried.visible = frame.has_item;
    this.treasure.visible = !frame.has_item;
    this.ring.visible = decision !== null;
    if (decision) this.ringMat.color.copy(decision.explored ? this.colors.explore : this.colors.exploit);

    const visible = new Set(frame.vision.map(([r, c]) => `${r},${c}`));
    const visionColor = frame.guard?.mode === "INVESTIGATE" ? this.colors.alarm : this.colors.vision;
    for (const [key, cell] of this.cells) {
      cell.vision.visible = visible.has(key);
      if (cell.vision.visible) cell.vision.material.color.copy(visionColor);
    }
    this.guard.visible = frame.guard !== null;
    if (frame.guard) {
      this.guard.position.set(frame.guard.position[1], 0, frame.guard.position[0]);
      this.guard.rotation.y = FACING_ANGLE[frame.guard.facing];
      this.guardNose.material.color.copy(visionColor);
    }
  }

  /** Karakterleri ve görüş alanını gizler (bölüm yüklenirken ya da yüklenemediğinde). */
  clearFrame() {
    if (!this.map) return;
    this.thief.visible = this.guard.visible = false;
    this.treasure.visible = true;
    for (const cell of this.cells.values()) cell.vision.visible = false;
  }

  /** Isı haritası ve politika okları. `phase`: sunucudaki PhaseMap ya da null (kapalı). */
  setHeat(phase, showArrows) {
    if (!this.map) return;
    this.heat = phase;
    for (const [key, cell] of this.cells) {
      const [r, c] = key.split(",").map(Number);
      const value = phase ? phase.value[r][c] : null;
      const color = phase ? heatColor(value) : null;
      cell.tile.material.color.copy(color ? new THREE.Color(color) : cell.base);
      cell.hatch.visible = phase !== null && value === null;
      const action = phase ? phase.policy[r][c] : null;
      cell.arrow.visible = showArrows && action !== null && action !== "WAIT";
      cell.dot.visible = showArrows && action === "WAIT";
      if (cell.arrow.visible) cell.arrow.rotation.y = ARROW_ANGLE[action];
    }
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
