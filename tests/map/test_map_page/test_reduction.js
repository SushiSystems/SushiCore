// test_reduction.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");

const {markImplied} = load(["reduction.js"], ["markImplied"]);

/** Returns which of the edges between numbered nodes a longer path already shows. */
function implied(size, pairs) {
  const edges = pairs.map(([source, target]) => ({source, target, member: false, implied: false}));
  markImplied(size, edges);
  return edges.map(edge => edge.implied);
}

test("a shortcut past a chain is implied and the chain is not", () => {
  assert.deepEqual(implied(3, [[0, 1], [1, 2], [0, 2]]), [false, false, true]);
});

test("the edges inside a circle of dependencies are all kept", () => {
  assert.deepEqual(implied(3, [[0, 1], [1, 2], [2, 0]]), [false, false, false]);
});
