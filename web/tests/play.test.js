import assert from "node:assert/strict";
import { test } from "node:test";

import {
  FIRST_UNSEEN_MUSEUM,
  MAX_SEED,
  addOutcome,
  evaluationRate,
  keyToAction,
  nextSeed,
  parseSeed,
  randomMuseumNumber,
  rateText,
  resultSummary,
  tallyTotal,
} from "../js/logic/play.js";

test("arrow keys, WASD (any case) and Space map to actions; other keys do not", () => {
  assert.equal(keyToAction("ArrowUp"), "UP");
  assert.equal(keyToAction("ArrowRight"), "RIGHT");
  assert.equal(keyToAction("a"), "LEFT");
  assert.equal(keyToAction("S"), "DOWN");
  assert.equal(keyToAction(" "), "WAIT");
  assert.equal(keyToAction("Enter"), null);
  assert.equal(keyToAction("q"), null);
});

test("seed input accepts grouped numbers and rejects the rest", () => {
  assert.equal(parseSeed("42"), 42);
  assert.equal(parseSeed(" 1 234 "), 1234);
  assert.equal(parseSeed("1,234"), 1234);
  assert.equal(parseSeed(String(MAX_SEED)), MAX_SEED);
  assert.equal(parseSeed(String(MAX_SEED + 1)), null);
  assert.equal(parseSeed("-1"), null);
  assert.equal(parseSeed("4.5e3"), null);
  assert.equal(parseSeed(""), null);
});

test("next seed counts up and wraps at the server limit", () => {
  assert.equal(nextSeed(41), 42);
  assert.equal(nextSeed(MAX_SEED), 0);
});

test("session tally counts outcomes without mutating the old tally", () => {
  const empty = {};
  const one = addOutcome(empty, "escaped");
  const two = addOutcome(addOutcome(one, "escaped"), "detected");
  assert.deepEqual(empty, {});
  assert.deepEqual(two, { escaped: 2, detected: 1 });
  assert.equal(tallyTotal(two), 3);
  assert.equal(rateText(2, 3), "67%");
  assert.equal(rateText(0, 0), "–");
});

test("evaluation rate is looked up per agent", () => {
  const evaluation = { seed: 10000, reports: [{ agent: "q-learning", success_rate: 0.99 }, { agent: "random", success_rate: 0 }] };
  assert.equal(evaluationRate(evaluation, "q-learning"), "99.0%");
  assert.equal(evaluationRate(evaluation, "random"), "0.0%");
  assert.equal(evaluationRate(evaluation, "shortest-path"), null);
  assert.equal(evaluationRate(null, "q-learning"), null);
});

test("result summary counts spotted steps and reads the last frame", () => {
  const frames = [
    { step: 0, spotted: false, has_item: false, total_reward: 0 },
    { step: 1, spotted: true, has_item: false, total_reward: -6 },
    { step: 2, spotted: true, has_item: true, total_reward: 44 },
    { step: 3, spotted: false, has_item: true, total_reward: 243 },
  ];
  assert.deepEqual(resultSummary(frames, "escaped"), { title: "Escaped in 3 steps", totalReward: 243, treasure: true, spotted: 2 });
  assert.equal(resultSummary(frames, "caught").title, "Caught after 3 steps");
});

test("random museums are never one of the DQN's training maps (1000-1099)", () => {
  assert.equal(randomMuseumNumber(() => 0), FIRST_UNSEEN_MUSEUM);
  assert.ok(FIRST_UNSEEN_MUSEUM > 1099);
  const highest = randomMuseumNumber(() => 0.999999999);
  assert.ok(Number.isInteger(highest) && highest < 1_000_000);
});
