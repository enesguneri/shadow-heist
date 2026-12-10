import assert from "node:assert/strict";
import { test } from "node:test";

import { fitFrame, hasDoor, headingFor, isInnerWall, paintingSlots, stride, wallKind } from "../js/logic/museum.js";

const ROWS = [
  "#######",
  "#E....#",
  "#.##..#",
  "#....##",
  "#.#..T#",
  "#.....#",
  "#######",
];

test("walls facing away from the camera are tall, walls in front are low", () => {
  assert.equal(wallKind(ROWS, 0, 3), "back"); // kuzey
  assert.equal(wallKind(ROWS, 4, 6), "back"); // doğu
  assert.equal(wallKind(ROWS, 6, 3), "front"); // güney
  assert.equal(wallKind(ROWS, 3, 0), "front"); // batı
  assert.equal(wallKind(ROWS, 0, 0), "back"); // köşe: yüksek duvar kazanır
});

test("a lone inner wall becomes a statue, connected ones planters", () => {
  assert.equal(wallKind(ROWS, 4, 2), "statue");
  assert.equal(wallKind(ROWS, 2, 2), "planter");
  assert.equal(wallKind(ROWS, 3, 5), "planter"); // doğu duvarına bitişik
  assert.equal(isInnerWall(ROWS, 2, 2), true);
  assert.equal(isInnerWall(ROWS, 0, 2), false);
  assert.equal(isInnerWall(ROWS, 1, 1), false);
});

test("paintings hang only in front of floor cells and away from the door", () => {
  const slots = paintingSlots(ROWS, [1, 1]);
  assert.deepEqual(slots, [
    { wall: "north", at: 3 },
    { wall: "north", at: 5 },
    { wall: "east", at: 2 },
    { wall: "east", at: 4 },
  ]);
  const blocked = ROWS.map((row, r) => (r === 1 ? "#E.#..#" : row));
  assert.ok(!paintingSlots(blocked, [1, 1]).some((s) => s.wall === "north" && s.at === 3));
  // Kapı yoksa (giriş kuzey duvarında değil) o köşeye de tablo asılabilir.
  assert.ok(paintingSlots(ROWS, [5, 1]).some((s) => s.wall === "north" && s.at === 1));
  assert.equal(hasDoor([1, 1]), true);
  assert.equal(hasDoor([5, 1]), false);
});

test("the thief faces the direction actually moved and keeps it while waiting", () => {
  assert.equal(headingFor("UP"), 0);
  assert.equal(headingFor("DOWN"), Math.PI);
  assert.equal(headingFor("LEFT"), -headingFor("RIGHT"));
  assert.equal(headingFor("WAIT"), null);
  assert.equal(headingFor(null), null); // ilk kare
});

test("a stride starts and ends standing still and alternates legs", () => {
  for (const progress of [0, 1]) {
    const { swing, lift } = stride(progress, 1);
    assert.ok(Math.abs(swing) < 1e-12 && lift < 1e-12);
  }
  assert.ok(stride(0.5, 1).swing > 0.7);
  assert.equal(stride(0.5, -1).swing, -stride(0.5, 1).swing);
});

test("the camera frame contains every point and keeps the aspect ratio", () => {
  const points = [[-3, -1], [5, 2], [0, 4]];
  for (const aspect of [0.7, 1, 1.8]) {
    const f = fitFrame(points, aspect);
    for (const [x, y] of points) {
      assert.ok(x >= f.left && x <= f.right && y >= f.bottom && y <= f.top);
    }
    assert.ok(Math.abs((f.right - f.left) / (f.top - f.bottom) - aspect) < 1e-9);
  }
});
