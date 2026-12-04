import assert from "node:assert/strict";
import { test } from "node:test";

import {
  MAX_EPISODES,
  formatDuration,
  parseEpisodes,
  polylinePoints,
  returnRange,
  shouldFetchSample,
  stateText,
} from "../js/logic/live.js";

test("episode count accepts grouped numbers within the server limit", () => {
  assert.equal(parseEpisodes("50 000"), 50000);
  assert.equal(parseEpisodes("20,000"), 20000);
  assert.equal(parseEpisodes(String(MAX_EPISODES)), MAX_EPISODES);
  assert.equal(parseEpisodes(String(MAX_EPISODES + 1)), null);
  assert.equal(parseEpisodes("0"), null);
  assert.equal(parseEpisodes("1e4"), null);
});

test("durations read like the wireframe", () => {
  assert.equal(formatDuration(38.4), "38 s");
  assert.equal(formatDuration(124), "2 min 04 s");
  assert.equal(formatDuration(3720), "1 h 02 min");
});

test("sample fetching follows the speed mode", () => {
  const status = (speed, latest) => ({ speed, latest_sample: latest });
  assert.equal(shouldFetchSample(status("sample", null), null, true), false); // henüz örnek yok
  assert.equal(shouldFetchSample(status("sample", 2000), 1000, false), false); // oynatma sürüyor: bekle
  assert.equal(shouldFetchSample(status("sample", 2000), 1000, true), true); // bitti: en yenisini al
  assert.equal(shouldFetchSample(status("sample", 2000), 2000, true), false); // zaten gösterildi
  assert.equal(shouldFetchSample(status("watch", 5), 4, false), true); // eğitim bizi bekliyor
  assert.equal(shouldFetchSample(status("full", 3000), 1000, true), false); // sahne durur
  assert.equal(shouldFetchSample(null, null, true), false);
});

test("return range covers the data and zero in steps of 50", () => {
  assert.deepEqual(returnRange([{ mean_return: -312 }, { mean_return: 168 }]), [-350, 200]);
  assert.deepEqual(returnRange([{ mean_return: 12 }]), [0, 50]);
  assert.deepEqual(returnRange([]), [0, 50]);
});

test("polyline maps episodes and values into the chart box", () => {
  const points = [{ episode: 0, escaped: 0 }, { episode: 50, escaped: 0.5 }, { episode: 100, escaped: 1 }];
  const box = { xMax: 100, yMin: 0, yMax: 1, width: 300, height: 60 };
  assert.equal(polylinePoints(points, "escaped", box), "0,60 150,30 300,0");
});

test("state text explains what the training is doing", () => {
  assert.equal(stateText({ state: "running", waiting_for_viewer: true }), "Waiting for this episode to finish playing");
  assert.equal(stateText({ state: "evaluating", evaluating_agent: "random" }), "Evaluating random (greedy, no exploration)");
  assert.equal(stateText({ state: "stopped", done: 23410 }), "Stopped at episode 23,410 · saved as incomplete");
});
