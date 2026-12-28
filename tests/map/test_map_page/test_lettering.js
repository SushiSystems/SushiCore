// test_lettering.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, plain} = require("./page_scripts.js");

const {clipped, wrapped} = load(["lettering.js"], ["clipped", "wrapped"]);
/** Measures ten pixels to a letter. */
const CONTEXT = {measureText: text => ({width: 10 * text.length})};

test("a text that fits is left alone and a longer one ends in an ellipsis", () => {
  assert.equal(clipped(CONTEXT, "matter", 60), "matter");
  assert.equal(clipped(CONTEXT, "matter", 40), "mat\u2026");
});

test("a long name breaks after an underscore", () => {
  assert.deepEqual(plain(wrapped(CONTEXT, "render_device_fixture", 140, 2)), ["render_device_", "fixture"]);
});

test("a name is never broken where one line is allowed", () => {
  assert.equal(wrapped(CONTEXT, "render_device", 80, 1).length, 1);
});
