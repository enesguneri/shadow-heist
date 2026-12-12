import assert from "node:assert/strict";
import { test } from "node:test";

import { frameAt, longestFrames, playStatus, stageRates, stageTitle } from "../js/logic/compare.js";

const stage = (episode, final = false) => ({ episode, final, treasure_rate: 0.38, success_rate: 0.004 });

test("stage titles name the untrained start, the middle episodes and the end of training", () => {
  assert.equal(stageTitle(stage(0)), "Start · untrained");
  assert.equal(stageTitle(stage(5000)), "Episode 5,000");
  assert.equal(stageTitle(stage(50000, true)), "End of training · episode 50,000");
});

test("stage rates are whole percentages over the test episodes", () => {
  assert.equal(stageRates(stage(5000), 100), "In 100 test episodes: treasure 38% · escaped 0%");
});

test("a finished stage waits on its last frame while the others keep playing (decision 4e.5)", () => {
  const frames = [{}, {}, {}];
  assert.deepEqual(frameAt(frames, 1), { index: 1, done: false });
  assert.deepEqual(frameAt(frames, 2), { index: 2, done: true });
  assert.deepEqual(frameAt(frames, 9), { index: 2, done: true });
});

test("status shows the step while playing and the outcome once the episode is over", () => {
  const play = { frames: [{}, {}, {}], steps: 2, outcome: "caught" };
  assert.equal(playStatus(play, 1), "step 1 / 2");
  assert.equal(playStatus(play, 5), "Caught after 2 steps");
  assert.equal(playStatus({ ...play, outcome: "timeout" }, 2), "Ran out of time after 2 steps");
});

test("the shared player is as long as the longest episode", () => {
  const short = { frames: [1, 2] };
  const long = { frames: [1, 2, 3, 4] };
  assert.equal(longestFrames([short, long, short]), long.frames);
  assert.deepEqual(longestFrames([]), []);
});
