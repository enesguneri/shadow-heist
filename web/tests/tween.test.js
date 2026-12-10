import assert from "node:assert/strict";
import { test } from "node:test";

import {
  Tween,
  easeInOutCubic,
  isSingleStep,
  moveDuration,
  nearestAngle,
  pulse,
  shortestAngle,
} from "../js/logic/tween.js";

const close = (actual, expected, eps = 1e-9) =>
  assert.ok(Math.abs(actual - expected) <= eps, `${actual} ≠ ${expected}`);

test("easing starts at 0, ends at 1, is symmetric and clamps outside [0, 1]", () => {
  assert.equal(easeInOutCubic(0), 0);
  assert.equal(easeInOutCubic(1), 1);
  close(easeInOutCubic(0.5), 0.5);
  close(easeInOutCubic(0.25) + easeInOutCubic(0.75), 1);
  assert.equal(easeInOutCubic(-3), 0);
  assert.equal(easeInOutCubic(7), 1);
});

test("shortest angle never turns more than half a circle", () => {
  const deg = (d) => (d * Math.PI) / 180;
  close(shortestAngle(deg(350), deg(10)), deg(20));
  close(shortestAngle(deg(10), deg(350)), deg(-20));
  close(shortestAngle(0, Math.PI), Math.PI); // tam ters yön: +π (−π değil), sonuç tek
  close(shortestAngle(Math.PI, 0), Math.PI);
  close(shortestAngle(0, deg(720 + 90)), deg(90));
  // Gardiyan WEST (+π/2) → SOUTH (π) → EAST (−π/2): ikinci dönüş −270° değil +90° olmalı
  close(nearestAngle(Math.PI, -Math.PI / 2), (3 * Math.PI) / 2);
});

test("only moves to a neighbouring cell (or staying put) are animated", () => {
  assert.equal(isSingleStep([3, 4], [3, 5]), true);
  assert.equal(isSingleStep([3, 4], [3, 4]), true); // WAIT ya da duvara çarpma
  assert.equal(isSingleStep([3, 4], [4, 5]), false); // çapraz: tek adımda olamaz
  assert.equal(isSingleStep([3, 4], [9, 1]), false); // yeni bölüm
  assert.equal(isSingleStep(null, [1, 1]), false);
});

test("move duration is a share of the step interval and never negative", () => {
  close(moveDuration(1000 / 6), 1000 / 6 * 0.8);
  assert.equal(moveDuration(-5), 0);
});

test("pulse oscillates between 0 and 1 with the given period", () => {
  assert.equal(pulse(0, 1000), 0);
  close(pulse(500, 1000), 1);
  close(pulse(1000, 1000), 0, 1e-12);
  close(pulse(250, 1000), 0.5);
});

test("tween reaches its target after the duration and reports done", () => {
  const tween = new Tween([0, 0]);
  tween.retarget([2, 4], 100, 200);
  assert.deepEqual(tween.value(100), [0, 0]);
  assert.deepEqual(tween.value(200), [1, 2]); // yarı yol (eğri simetrik)
  assert.deepEqual(tween.value(300), [2, 4]);
  assert.deepEqual(tween.value(5000), [2, 4]);
  assert.equal(tween.progress(50), 0);
  assert.equal(tween.progress(150), 0.25);
  assert.equal(tween.progress(5000), 1);
  assert.equal(new Tween([1]).progress(0), 1); // hareket yok
  assert.equal(tween.done(250), false);
  assert.equal(tween.done(300), true);
});

test("retargeting mid-flight continues from the current value (no jump)", () => {
  const tween = new Tween([0]);
  tween.retarget([10], 0, 100);
  const middle = tween.value(50)[0];
  tween.retarget([0], 50, 100);
  close(tween.value(50)[0], middle);
  assert.deepEqual(tween.value(150), [0]);
});

test("zero duration (seek, reduced motion) snaps immediately", () => {
  const tween = new Tween([1, 1]);
  tween.retarget([5, 6], 0, 0);
  assert.deepEqual(tween.value(0), [5, 6]);
  assert.equal(tween.done(0), true);
  tween.retarget([0, 0], 0, 100);
  tween.snap([3, 3]);
  assert.deepEqual(tween.value(10), [3, 3]);
});

test("targets() detects an unchanged target so redraws do not restart the motion", () => {
  const tween = new Tween([0, 0]);
  tween.retarget([1, 2], 0, 100);
  assert.equal(tween.targets([1, 2]), true);
  assert.equal(tween.targets([1, 3]), false);
  assert.equal(tween.targets([1]), false);
});
