// test_log_scale.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");

const {LogScale} = load(["log_scale.js"], ["LogScale"]);

test("equal ratios take equal distances", () => {
  const scale = new LogScale([1, 100], 0, 200, 10);
  assert.deepEqual([1, 10, 100].map(value => Math.round(scale.at(value))), [0, 100, 200]);
});

test("a pixel leads back to its value", () => {
  const scale = new LogScale([1, 100], 300, 0, 10);
  assert.ok(Math.abs(scale.value(scale.at(37)) - 37) < 1e-9);
});

test("a single value still has an axis", () => {
  const scale = new LogScale([10], 0, 100, 10);
  assert.ok(Number.isFinite(scale.at(10)));
});

test("a value that is not positive does not stretch the axis", () => {
  assert.equal(new LogScale([0, 10, 100], 0, 100, 10).at(10), 0);
});

test("the ticks stay below the number asked for", () => {
  assert.deepEqual(Array.from(new LogScale([1, 2 ** 12], 0, 1, 2).ticks(4)), [1, 8, 64, 512, 4096]);
});
