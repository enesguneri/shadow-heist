import assert from "node:assert/strict";
import { test } from "node:test";

import {
  FIRST_UNSEEN_MUSEUM,
  MAX_SEED,
  addOutcome,
  agentHeadline,
  evaluationRate,
  keyToAction,
  nextSeed,
  parseSeed,
  randomMuseumNumber,
  rateText,
  resultSummary,
  sessionLine,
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

const EVALUATION = { reports: [{ agent: "q-learning", success_rate: 0.99, episodes: 1000 }, { agent: "random", success_rate: 0, episodes: 1000 }] };

test("headline on the run's own map is the saved evaluation", () => {
  const h = agentHeadline({ agent: "q-learning", evaluation: EVALUATION, museum: null, runId: "level_02_seed0" });
  assert.equal(h.value, "99.0%");
  assert.equal(h.caption, "escaped in 1,000 test episodes");
  assert.equal(h.hint, null);
});

test("headline without an evaluation says how to create one", () => {
  const h = agentHeadline({ agent: "shortest-path", evaluation: EVALUATION, museum: null, runId: "level_02_seed0" });
  assert.equal(h.value, "–");
  assert.equal(h.hint, "python -m shadow_heist.cli.evaluate --run level_02_seed0");
});

test("headline for DQN is its unseen-museum rate, or how to train it", () => {
  const dqn = { unseen_success: 0.735, maps: 20 };
  assert.equal(agentHeadline({ agent: "dqn", dqn }).value, "74%");
  assert.match(agentHeadline({ agent: "dqn", dqn }).caption, /20 museums it never saw/);
  assert.match(agentHeadline({ agent: "dqn", dqn: null }).hint, /experiments run generalization/);
});

test("headline on a new museum is this session's rate (no evaluation exists there)", () => {
  const museum = { size: 12, number: 5000 };
  assert.equal(agentHeadline({ agent: "q-learning", evaluation: EVALUATION, museum, tally: {} }).value, "–");
  const h = agentHeadline({ agent: "q-learning", evaluation: EVALUATION, museum, tally: { escaped: 1, caught: 3 } });
  assert.equal(h.value, "25%");
  assert.equal(h.caption, "escaped in 4 new museums this session");
});

test("session line is empty until an episode has finished", () => {
  assert.equal(sessionLine({}), "");
  assert.equal(sessionLine({ escaped: 2, detected: 1 }), "This session: 2 of 3 escaped");
});
