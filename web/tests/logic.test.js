// Çizim yapmayan tarayıcı mantığının testleri. Paket kurmadan çalışır:
//   node --test web/tests/

import assert from "node:assert/strict";
import { test } from "node:test";

import { bestActions, decisionAt, eventMarkers, phaseFor } from "../js/logic/episode.js";
import { HEAT_COLORS, heatColor } from "../js/logic/heat.js";
import {
  episodeAtFraction,
  filterEpisodes,
  outcomeBuckets,
  pageContaining,
  pageCount,
  pageOf,
  parseEpisodeInput,
  quickJumps,
  replayPlan,
} from "../js/logic/history.js";

// ------------------------------------------------------------------ ısı rengi
test("heat scale ends and middle use the palette colours", () => {
  assert.equal(heatColor(-200), HEAT_COLORS.negative);
  assert.equal(heatColor(0), HEAT_COLORS.neutral);
  assert.equal(heatColor(200), HEAT_COLORS.positive);
});

test("heat values outside the fixed scale are clamped", () => {
  assert.equal(heatColor(-999), HEAT_COLORS.negative);
  assert.equal(heatColor(450), HEAT_COLORS.positive);
});

test("heat colour of +100 lies halfway between neutral and positive", () => {
  // neutral #2A313B, positive #4FA3A5. Kırmızı kanal: (42 + 79) / 2 = 60.5 → 61 = 0x3D.
  assert.equal(heatColor(100), "#3D6A70");
});

test("unknown cells have no heat colour", () => {
  assert.equal(heatColor(null), null);
  assert.equal(heatColor(undefined), null);
  assert.equal(heatColor(NaN), null);
});

// ------------------------------------------------------------------ Q paneli
test("best actions include every tie", () => {
  assert.deepEqual(bestActions([1, 5, 2, 5, 0]), [1, 3]);
  assert.deepEqual(bestActions([-3, -1, -2, -9, -1.5]), [1]);
  assert.deepEqual(bestActions([]), []);
});

const ACTIONS = ["UP", "DOWN", "LEFT", "RIGHT", "WAIT"];
const frame = (extra) => ({
  has_item: false, spotted: false, heard: false, slipped: false, action: null,
  q_values: [], explored: false, ...extra,
});

test("decision at frame k comes from frame k+1 and marks exploration", () => {
  const frames = [
    frame({}),
    frame({ action: "UP", q_values: [1, 0, 0, 4, 0], explored: true }),
    frame({ action: "RIGHT", q_values: [0, 0, 0, 2, 0], explored: false }),
  ];
  assert.deepEqual(decisionAt(frames, 0, ACTIONS), {
    qValues: [1, 0, 0, 4, 0], chosen: 0, best: [3], explored: true,
  });
  assert.equal(decisionAt(frames, 1, ACTIONS).chosen, 3);
  assert.equal(decisionAt(frames, 2, ACTIONS), null); // son kare: karar yok
});

// ------------------------------------------------------------------ olay işaretleri
test("event markers find treasure pickup, spotted, heard and slips", () => {
  const frames = [
    frame({}),
    frame({ slipped: true }),
    frame({ has_item: true, heard: true }),
    frame({ has_item: true, spotted: true }),
  ];
  assert.deepEqual(eventMarkers(frames), [
    { step: 1, kind: "slip" },
    { step: 2, kind: "treasure" },
    { step: 2, kind: "heard" },
    { step: 3, kind: "spotted" },
  ]);
});

test("treasure marker appears only once even though has_item stays true", () => {
  const frames = [frame({}), frame({ has_item: true }), frame({ has_item: true })];
  assert.equal(eventMarkers(frames).filter((e) => e.kind === "treasure").length, 1);
});

test("auto phase follows has_item; off hides the heatmap", () => {
  assert.equal(phaseFor("auto", frame({ has_item: false })), "before");
  assert.equal(phaseFor("auto", frame({ has_item: true })), "after");
  assert.equal(phaseFor("before", frame({ has_item: true })), "before");
  assert.equal(phaseFor("off", frame({})), null);
});

// ------------------------------------------------------------------ bölüm listesi
const HISTORY = {
  outcome: ["timeout", "caught", "escaped", "detected", "escaped"],
  total_reward: [-300, -220, 150, -230, 190],
  steps: [300, 20, 80, 30, 40],
  epsilon: [1, 0.9, 0.8, 0.7, 0.6],
  picked_item: [false, true, true, false, true],
};

test("filtering keeps episode numbers", () => {
  assert.deepEqual(filterEpisodes(HISTORY, "all"), [0, 1, 2, 3, 4]);
  assert.deepEqual(filterEpisodes(HISTORY, "escaped"), [2, 4]);
  assert.deepEqual(filterEpisodes(HISTORY, "detected"), [3]);
});

test("paging splits into pages of the given size", () => {
  const items = Array.from({ length: 250 }, (_, i) => i);
  assert.equal(pageCount(250), 3);
  assert.equal(pageCount(0), 1);
  assert.deepEqual(pageOf(items, 2).slice(0, 2), [200, 201]);
  assert.equal(pageOf(items, 2).length, 50);
  assert.equal(pageContaining(items, 199), 1);
  assert.equal(pageContaining([2, 4], 3), null);
});

test("quick jumps find first escape, first pickup and last episode", () => {
  assert.deepEqual(quickJumps(HISTORY), { firstEscape: 2, firstPickup: 1, last: 4 });
  const none = { outcome: ["timeout"], picked_item: [false] };
  assert.deepEqual(quickJumps(none), { firstEscape: null, firstPickup: null, last: 0 });
});

test("outcome buckets average consecutive episodes; caught counts as detected", () => {
  const buckets = outcomeBuckets(HISTORY, 2); // [0,1] ve [2,3,4]
  assert.deepEqual(buckets[0], { start: 0, end: 2, escaped: 0, detected: 0.5, timeout: 0.5 });
  assert.equal(buckets[1].escaped, 2 / 3);
  assert.equal(outcomeBuckets(HISTORY, 300).length, 5); // bölümden fazla kova olmaz
});

test("chart position maps to an episode and is clamped", () => {
  assert.equal(episodeAtFraction(HISTORY, 0), 0);
  assert.equal(episodeAtFraction(HISTORY, 0.5), 2);
  assert.equal(episodeAtFraction(HISTORY, 1), 4);
  assert.equal(episodeAtFraction(HISTORY, 7), 4);
});

test("go-to input accepts grouped numbers and rejects out-of-range ones", () => {
  assert.equal(parseEpisodeInput("3", HISTORY), 3);
  assert.equal(parseEpisodeInput(" 4 ", HISTORY), 4);
  assert.equal(parseEpisodeInput("5", HISTORY), null);
  assert.equal(parseEpisodeInput("-1", HISTORY), null);
  assert.equal(parseEpisodeInput("abc", HISTORY), null);
  assert.equal(parseEpisodeInput("", HISTORY), null);
  const big = { outcome: new Array(20000).fill("escaped") };
  assert.equal(parseEpisodeInput("12 345", big), 12345);
});

test("replay plan starts from the checkpoint at or before the episode", () => {
  assert.deepEqual(replayPlan(914, 1000), { checkpoint: 0, rerun: 914 });
  assert.deepEqual(replayPlan(49999, 1000), { checkpoint: 49000, rerun: 999 });
  assert.deepEqual(replayPlan(3000, 1000), { checkpoint: 3000, rerun: 0 });
});
