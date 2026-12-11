import assert from "node:assert/strict";
import { test } from "node:test";

import { initialTheme, otherTheme, themeButtonLabel } from "../js/logic/theme.js";

test("a saved theme wins over the computer's setting", () => {
  assert.equal(initialTheme("dark", true), "dark");
  assert.equal(initialTheme("light", false), "light");
});

test("without a valid saved theme the computer's setting decides", () => {
  assert.equal(initialTheme(null, true), "light");
  assert.equal(initialTheme(null, false), "dark");
  assert.equal(initialTheme("purple", true), "light");
});

test("the button names the theme it switches to", () => {
  assert.equal(otherTheme("dark"), "light");
  assert.equal(otherTheme("light"), "dark");
  assert.equal(themeButtonLabel("dark"), "☀ Light");
  assert.equal(themeButtonLabel("light"), "☾ Dark");
});
