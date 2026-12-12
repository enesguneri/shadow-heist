// Sahne modellerinin ortak parçaları: malzeme, sabit geometri birleştirme, canvas ve resim dokuları.

import * as THREE from "../../vendor/three/three.module.js";

export function standard(color, options = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.75, metalness: 0, ...options });
}

const loader = new THREE.TextureLoader();
const textures = new Map();

/**
 * `web/assets/textures` altındaki bir resim (Sprint 4e). Dokular Antigravity CLI ile üretildi. Her dosya bir kez
 * yüklenir ve bütün sahnelerde paylaşılır; `userData.shared` olduğu için harita değişince silinmez.
 * `color: false`: gri ayrıntı dokusu. Köşe rengiyle çarpılır; temanın rengi ve dama deseni korunur, yüzeye yalnızca
 * mermer damarı ya da kumaş dokusu eklenir (karar 4e.8: soluk, düşük kontrastlı).
 */
export function sharedTexture(file, { color = false } = {}) {
  if (!textures.has(file)) {
    const texture = loader.load(`assets/textures/${file}`);
    texture.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
    texture.anisotropy = 4;
    texture.userData.shared = true;
    textures.set(file, texture);
  }
  return textures.get(file);
}

export function addMesh(parent, geometry, material, x = 0, y = 0, z = 0) {
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(x, y, z);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  parent.add(mesh);
  return mesh;
}

/**
 * Hareket etmeyen yüzlerce parçayı tek bir mesh'te birleştirir. Her mesh ekran kartına ayrı bir çizim
 * çağrısıdır; müze ayrı parçalar olarak çizilseydi bir karede yüzlerce çağrı gerekirdi. Renk, köşe başına
 * saklandığı için tek malzeme yeter.
 */
export class StaticMesh {
  constructor() {
    this.positions = [];
    this.normals = [];
    this.colors = [];
    this.uvs = [];
  }

  /**
   * `uv`: dokunun parçaya nasıl oturacağı. `scale` ve `offset` dokunun bir bölümünü seçer, `quarter` onu 90°'nin
   * katları kadar döndürür: aynı mermer levha her karoda başka bir parçasıyla görünür, tekrar göze batmaz.
   */
  add(geometry, color, x, y, z, { rotation = [0, 0, 0], scale = [1, 1, 1], uv = {} } = {}) {
    const flat = geometry.index ? geometry.toNonIndexed() : geometry;
    const matrix = new THREE.Matrix4().compose(
      new THREE.Vector3(x, y, z),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(...rotation)),
      new THREE.Vector3(...scale),
    );
    flat.applyMatrix4(matrix);
    const rgb = new THREE.Color(color);
    const { position, normal, uv: uvs } = flat.attributes;
    const { scale: size = 1, offset = [0, 0], quarter = 0 } = uv;
    for (let i = 0; i < position.count; i++) {
      this.positions.push(position.getX(i), position.getY(i), position.getZ(i));
      this.normals.push(normal.getX(i), normal.getY(i), normal.getZ(i));
      this.colors.push(rgb.r, rgb.g, rgb.b);
      let [u, v] = uvs ? [uvs.getX(i), uvs.getY(i)] : [0, 0];
      for (let q = 0; q < quarter; q++) [u, v] = [v, 1 - u];
      this.uvs.push(u * size + offset[0], v * size + offset[1]);
    }
    flat.dispose();
    geometry.dispose();
  }

  /** `map`: köşe rengiyle çarpılan doku (sharedTexture) ya da null. */
  build({ cast, receive, roughness = 0.75, map = null }) {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(this.positions, 3));
    geometry.setAttribute("normal", new THREE.Float32BufferAttribute(this.normals, 3));
    geometry.setAttribute("color", new THREE.Float32BufferAttribute(this.colors, 3));
    geometry.setAttribute("uv", new THREE.Float32BufferAttribute(this.uvs, 2));
    const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ vertexColors: true, roughness, map }));
    mesh.castShadow = cast;
    mesh.receiveShadow = receive;
    return mesh;
  }
}

export function canvasTexture(width, height, draw) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d"), width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

/** Işık konisi ve huzmesi: bir uçta parlak, öbür uçta sönen saydam malzeme. */
export function beamMaterial(color, opacity) {
  const alphaMap = canvasTexture(4, 128, (ctx, w, h) => {
    const gradient = ctx.createLinearGradient(0, 0, 0, h);
    gradient.addColorStop(0, "#fff");
    gradient.addColorStop(1, "#000");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, w, h);
  });
  return new THREE.MeshBasicMaterial({
    color, opacity, alphaMap, transparent: true, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending,
  });
}

/** Tekrarlanabilir küçük rastgele sayı üreteci (yalnızca süs: yaprakların yeri, tabloların deseni). */
export function seededRandom(seed) {
  let state = (seed * 9301 + 49297) % 233280;
  return () => (state = (state * 9301 + 49297) % 233280) / 233280;
}
