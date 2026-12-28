// test_board.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");

const {Board} = load(["board.js"], ["Board"]);

/** Returns a board whose last frame drew an open module with a file in it. */
function drawn(alpha) {
  const board = new Board({getContext: () => null}, null);
  board.drawn = [{node: 1, x: 0, y: 0, w: 100, h: 100, alpha: 1}, {node: 2, x: 10, y: 10, w: 20, h: 20, alpha}];
  return board;
}

test("the innermost box under the pointer is taken", () => {
  assert.deepEqual([drawn(1).at(15, 15), drawn(1).at(50, 50), drawn(1).at(200, 5)], [2, 1, -1]);
});

test("a box that has hardly faded in is not taken yet", () => assert.equal(drawn(0.2).at(15, 15), 1));
