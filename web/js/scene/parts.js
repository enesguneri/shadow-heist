// Sahne modellerinin ortak parçaları: malzeme, sabit geometri birleştirme ve canvas dokuları.

import * as THREE from "../../vendor/three/three.module.js";

export function standard(color, options = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.75, metalness: 0, ...options });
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
  }

  add(geometry, color, x, y, z, { rotation = [0, 0, 0], scale = [1, 1, 1] } = {}) {
    const flat = geometry.index ? geometry.toNonIndexed() : geometry;
    const matrix = new THREE.Matrix4().compose(
      new THREE.Vector3(x, y, z),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(...rotation)),
      new THREE.Vector3(...scale),
    );
    flat.applyMatrix4(matrix);
    const rgb = new THREE.Color(color);
    const { position, normal } = flat.attributes;
    for (let i = 0; i < position.count; i++) {
      this.positions.push(position.getX(i), position.getY(i), position.getZ(i));
      this.normals.push(normal.getX(i), normal.getY(i), normal.getZ(i));
      this.colors.push(rgb.r, rgb.g, rgb.b);
    }
    flat.dispose();
    geometry.dispose();
  }

  build({ cast, receive, roughness = 0.75 }) {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(this.positions, 3));
    geometry.setAttribute("normal", new THREE.Float32BufferAttribute(this.normals, 3));
    geometry.setAttribute("color", new THREE.Float32BufferAttribute(this.colors, 3));
    const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ vertexColors: true, roughness }));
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
