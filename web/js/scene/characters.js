// Hırsız ve gardiyan: kodla kurulan low-poly figürler (hazır model dosyası yok). Kuzeye (−Z) bakarlar.
// Her figür { body, legs, arms } döndürür; yürüyüş ve duruş bu parçalar döndürülerek yapılır.
// 4e: kıyafetlerde kumaş dokusu, boyun, burun ve kulak; baş gövdeye göre biraz küçüldü (daha gerçekçi oran).

import * as THREE from "../../vendor/three/three.module.js";
import { addMesh, beamMaterial, canvasTexture, sharedTexture, standard } from "./parts.js";

const INK = "#14171D";
const GOLD = "#F2C14E";
const HEAD_SCALE = 0.88; // 4e: baş, gövdeye göre biraz küçük

/** Kumaş: gri dokuyla çarpılan renk (karar 4e.8). */
function cloth(color, options = {}) {
  return standard(color, { map: sharedTexture("weave.jpg"), roughness: 0.92, ...options });
}

/** Boyun, burun ve kulaklar: başın yüz tarafı −Z. */
function face(head, skin, neckY) {
  addMesh(head.parent, new THREE.CylinderGeometry(0.06, 0.07, 0.1, 16), skin, 0, neckY, 0);
  addMesh(head, new THREE.SphereGeometry(0.03, 12, 10), skin, 0, -0.035, -0.18).scale.set(0.9, 1, 1.1);
  for (const x of [-0.18, 0.18]) addMesh(head, new THREE.SphereGeometry(0.04, 12, 10), skin, x, -0.01, 0).scale.set(0.45, 1, 0.8);
}

/** Kol ya da bacak: ucundan (omuz, kalça) dönen bir grup; altında el ya da ayakkabı. */
function limb(parent, x, y, radius, length, material, tipMaterial) {
  const pivot = new THREE.Group();
  pivot.position.set(x, y, 0);
  parent.add(pivot);
  addMesh(pivot, new THREE.CapsuleGeometry(radius, length, 4, 10), material, 0, -length / 2 - radius * 0.6, 0);
  const tip = addMesh(pivot, new THREE.SphereGeometry(radius * 1.2, 12, 10), tipMaterial, 0, -length - radius * 1.5, -0.02);
  tip.scale.set(1, 0.8, 1.45);
  return pivot;
}

/** Gövde: alttan üste [yarıçap, yükseklik] noktaları arasında halkalar. */
function torso(parent, profile, materials) {
  for (let i = 0; i < profile.length - 1; i++) {
    const [r0, y0] = profile[i];
    const [r1, y1] = profile[i + 1];
    addMesh(parent, new THREE.CylinderGeometry(r1, r0, y1 - y0, 24), materials[i % materials.length], 0, (y0 + y1) / 2, 0);
  }
}

export function makeThief() {
  const body = new THREE.Group();
  const dark = cloth("#262B36");
  const sage = cloth("#7FCBB0");
  const skin = standard("#E3B48F", { roughness: 0.6 });
  const ink = standard(INK);
  const legs = [-0.085, 0.085].map((x) => limb(body, x, 0.31, 0.07, 0.14, dark, ink));
  // Çizgili kazak
  torso(body, [[0.165, 0.29], [0.19, 0.36], [0.195, 0.43], [0.185, 0.5], [0.165, 0.57], [0.12, 0.63]], [sage, cloth("#F0EBDD")]);
  addMesh(body, new THREE.CylinderGeometry(0.168, 0.15, 0.06, 24), dark, 0, 0.27, 0);
  const arms = [-0.22, 0.22].map((x) => limb(body, x, 0.57, 0.055, 0.15, sage, skin));

  const head = new THREE.Group();
  head.position.y = 0.77;
  head.scale.setScalar(HEAD_SCALE);
  body.add(head);
  addMesh(head, new THREE.SphereGeometry(0.185, 28, 20), skin);
  face(head, skin, 0.645);
  addMesh(head, new THREE.SphereGeometry(0.19, 28, 10, 0, Math.PI * 2, 1.28, 0.5), ink); // maske
  const white = standard("#FFFFFF", { emissive: "#FFFFFF", emissiveIntensity: 0.35 });
  for (const x of [-0.068, 0.068]) {
    addMesh(head, new THREE.SphereGeometry(0.04, 12, 10), white, x, 0, -0.167).scale.z = 0.55;
    addMesh(head, new THREE.SphereGeometry(0.017, 8, 8), ink, x, 0, -0.19);
  }
  addMesh(head, new THREE.SphereGeometry(0.195, 28, 12, 0, Math.PI * 2, 0, 1.18), dark, 0, 0.012, 0); // bere
  addMesh(head, new THREE.TorusGeometry(0.178, 0.026, 10, 30), sage, 0, 0.085, 0).rotation.x = Math.PI / 2;
  addMesh(head, new THREE.SphereGeometry(0.045, 12, 10), sage, 0, 0.215, 0);

  // Sırt çuvalı: hazine alınınca görünür
  const sack = new THREE.Group();
  sack.position.set(0.02, 0.5, 0.23);
  body.add(sack);
  const burlap = cloth("#A97C4C", { roughness: 1 });
  addMesh(sack, new THREE.SphereGeometry(0.18, 16, 14), burlap).scale.set(1, 1.08, 0.85);
  addMesh(sack, new THREE.ConeGeometry(0.075, 0.12, 12), burlap, 0, 0.22, -0.02).rotation.x = Math.PI;
  addMesh(sack, new THREE.TorusGeometry(0.05, 0.014, 8, 16), standard(GOLD), 0, 0.175, -0.02).rotation.x = Math.PI / 2;
  return { body, legs, arms, sack };
}

export function makeGuard() {
  const body = new THREE.Group();
  const navy = cloth("#22315C");
  const blue = cloth("#4A72D8");
  const ink = standard("#161B27");
  const skin = standard("#D9A27C", { roughness: 0.6 });
  const gold = standard(GOLD, { metalness: 0.4, roughness: 0.4 });
  const legs = [-0.095, 0.095].map((x) => limb(body, x, 0.36, 0.08, 0.17, navy, ink));
  torso(body, [[0.17, 0.34], [0.2, 0.42], [0.225, 0.58], [0.21, 0.66], [0.13, 0.72]], [blue]);
  addMesh(body, new THREE.CylinderGeometry(0.205, 0.185, 0.055, 24), ink, 0, 0.37, 0); // kemer
  addMesh(body, new THREE.BoxGeometry(0.07, 0.055, 0.02), gold, 0, 0.37, -0.2);
  addMesh(body, new THREE.BoxGeometry(0.045, 0.2, 0.02), ink, 0, 0.56, -0.213).rotation.x = -0.08; // kravat
  addMesh(body, new THREE.CylinderGeometry(0.035, 0.035, 0.015, 6), gold, -0.1, 0.6, -0.195).rotation.x = Math.PI / 2; // rozet
  for (const x of [-0.2, 0.2]) addMesh(body, new THREE.BoxGeometry(0.1, 0.025, 0.13), gold, x, 0.685, 0); // apoletler
  const arms = [-0.25, 0.25].map((x) => limb(body, x, 0.65, 0.06, 0.17, blue, skin));

  const head = new THREE.Group();
  head.position.y = 0.86;
  head.scale.setScalar(HEAD_SCALE);
  body.add(head);
  addMesh(head, new THREE.SphereGeometry(0.18, 28, 20), skin);
  face(head, skin, 0.735);
  for (const x of [-0.065, 0.065]) addMesh(head, new THREE.SphereGeometry(0.022, 10, 8), ink, x, 0.01, -0.172);
  addMesh(head, new THREE.CapsuleGeometry(0.022, 0.1, 4, 8), standard("#4B3222"), 0, -0.065, -0.172).rotation.z = Math.PI / 2; // bıyık
  addMesh(head, new THREE.CylinderGeometry(0.19, 0.182, 0.07, 28), ink, 0, 0.095, 0); // şapka
  addMesh(head, new THREE.CylinderGeometry(0.225, 0.19, 0.075, 28), navy, 0, 0.165, 0);
  const brim = addMesh(head, new THREE.CylinderGeometry(0.15, 0.15, 0.022, 24), ink, 0, 0.07, -0.13);
  brim.scale.z = 0.75;
  brim.rotation.x = -0.18;
  addMesh(head, new THREE.CylinderGeometry(0.04, 0.04, 0.02, 5), gold, 0, 0.15, -0.205).rotation.x = Math.PI / 2;

  // El feneri. Işığı kısa ve yalnızca süstür; gardiyanın gerçekten gördüğü yer boyalı karolardır (karar 4b.1).
  const torch = new THREE.Group();
  torch.position.set(0.24, 0.6, -0.3);
  body.add(torch);
  addMesh(torch, new THREE.CylinderGeometry(0.035, 0.03, 0.16, 12), ink).rotation.x = Math.PI / 2;
  const lens = standard("#FFE9A8", { emissive: "#FFD66B", emissiveIntensity: 1 });
  addMesh(torch, new THREE.CylinderGeometry(0.055, 0.04, 0.05, 14), lens, 0, 0, -0.1).rotation.x = -Math.PI / 2;
  const cone = new THREE.ConeGeometry(0.42, 1.35, 32, 1, true).translate(0, -0.675, 0);
  const beam = new THREE.Mesh(cone, beamMaterial("#FFE2A0", 0.5));
  beam.rotation.x = Math.PI / 2 - 0.3;
  beam.position.z = -0.12;
  torch.add(beam);

  const alert = alertBubble();
  alert.position.y = 1.5;
  return { body, legs, arms, alert };
}

/** Gardiyanın başının üstündeki kırmızı "!" balonu (INVESTIGATE). */
function alertBubble() {
  const map = canvasTexture(128, 128, (ctx) => {
    ctx.fillStyle = "#D8463D";
    ctx.beginPath();
    ctx.arc(64, 54, 46, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.moveTo(44, 88);
    ctx.lineTo(64, 124);
    ctx.lineTo(84, 88);
    ctx.fill();
    ctx.fillStyle = "#fff";
    ctx.font = "bold 70px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("!", 64, 58);
  });
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map, depthTest: false }));
  sprite.scale.set(0.5, 0.5, 1);
  sprite.renderOrder = 10;
  return sprite;
}

/** Hırsızın duruşu. `handsUp`: kaçınca sevinç, yakalanınca teslim. */
export function poseThief(thief, swing, lift, handsUp) {
  thief.body.position.y = lift;
  thief.legs[0].rotation.x = swing;
  thief.legs[1].rotation.x = -swing;
  thief.arms.forEach((arm, i) => {
    const side = i === 0 ? -1 : 1;
    arm.rotation.x = handsUp ? 0 : swing * -side;
    arm.rotation.z = handsUp ? side * 2.6 : side * 0.25;
  });
}

/** Gardiyanın duruşu: sağ eli feneri tuttuğu için yalnızca sol kolu sallanır. */
export function poseGuard(guard, swing, lift) {
  guard.body.position.y = lift;
  guard.legs[0].rotation.x = swing;
  guard.legs[1].rotation.x = -swing;
  guard.arms[0].rotation.set(-swing, 0, -0.22);
  guard.arms[1].rotation.set(1.25, 0, -0.1);
}
