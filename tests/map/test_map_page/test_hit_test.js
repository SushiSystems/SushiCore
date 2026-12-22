// test_hit_test.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");

const {nodeAt} = load(["dots.js", "hit_test.js"], ["nodeAt"]);

const SCENE = {outline: {tree: {files: []}}, graph: {users: new Map()}};

/** Returns a drawn open circle at `x` on the horizontal axis. */
function circle(node, x, reach) { return {node, x, y: 0, reach, alpha: 1, open: 1, holds: true}; }

/** Returns a drawn closed file at `x` on the horizontal axis, faded in by `alpha`. */
function dot(node, x, alpha = 1) { return {node, x, y: 0, reach: 100, alpha, open: 0, holds: false}; }

test("a dot beside the pointer is hit before the open circle around it", () => {
  assert.equal(nodeAt(SCENE, [circle(1, 0, 200), dot(2, 50)], 1, 55, 0), 2);
});

test("away from every dot the smallest open circle holding the point is hit", () => {
  assert.equal(nodeAt(SCENE, [circle(1, 0, 200), circle(2, 0, 80), dot(3, 60)], 1, 30, 0), 2);
});

test("a node faded in less than half is not hit", () => {
  assert.equal(nodeAt(SCENE, [dot(1, 0, 0.4)], 1, 0, 0), -1);
});

test("the empty canvas hits nothing", () => {
  assert.equal(nodeAt(SCENE, [circle(1, 0, 200), dot(2, 0)], 1, 500, 0), -1);
});
