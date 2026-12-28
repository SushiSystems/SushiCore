// test_threads.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, plain} = require("./page_scripts.js");

const {borderPoint} = load(["threads.js"], ["borderPoint"]);
const BOX = {x: 0, y: 0, w: 100, h: 20};

test("a line leaves a box at the side it heads for", () => {
  assert.deepEqual(plain(borderPoint(BOX, 500, 10)), [100, 10]);
  assert.deepEqual(plain(borderPoint(BOX, 50, 500)), [50, 20]);
});
