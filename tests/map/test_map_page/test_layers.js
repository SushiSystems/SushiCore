// test_layers.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData, plain} = require("./page_scripts.js");

const {heightsOf, ReadingOrder, Tree, Outline} = load(
  ["tree.js", "outline.js", "layers.js"], ["heightsOf", "ReadingOrder", "Tree", "Outline"]);

test("a node stands above everything it uses, by the longest way down", () => {
  const heights = heightsOf([1, 2, 3, 4], [[1, 2], [2, 3], [1, 3]]);
  assert.deepEqual(plain([...heights]), [[1, 2], [2, 1], [3, 0], [4, -1]]);
});

test("the members of a circle share a height above what the circle uses", () => {
  const heights = heightsOf([1, 2, 3], [[1, 2], [2, 1], [2, 3]]);
  assert.deepEqual(plain([...heights]), [[1, 1], [2, 1], [3, 0]]);
});

/** Returns the reading order of two folders where `low` uses `high`, with some declared tiers. */
function names(tiers) {
  const data = pageData(["m/low/a.cpp", "m/high/b.hpp", "n.md"], {"m/low": "library", "m/high": "library"},
    [["m/low/a.cpp", "m/high/b.hpp"]]);
  const tree = new Tree("r", data.nodes, data.modules, data.includes), outline = new Outline(tree);
  const order = new ReadingOrder(outline, data.includes, tiers.map(tier => data.node(tier)));
  return plain(order.children(data.node("m")).map(node => tree.name[node]));
}

test("a user is read before what it uses", () => assert.deepEqual(names([]), ["low", "high"]));

test("the declared tiers keep their order whatever the code does", () => {
  assert.deepEqual(names(["m/high", "m/low"]), ["high", "low"]);
});

test("the modules are listed in reading order at every depth, a module before those inside it", () => {
  const data = pageData(["m/low/a.cpp", "m/low/in/i.cpp", "m/high/b.hpp", "n.md"],
    {"m/low": "library", "m/low/in": "library", "m/high": "library"}, [["m/low/a.cpp", "m/high/b.hpp"]]);
  const outline = new Outline(new Tree("r", data.nodes, data.modules, data.includes));
  const listed = new ReadingOrder(outline, data.includes, []).modules();
  assert.deepEqual(plain(listed), ["m/low", "m/low/in", "m/high"].map(path => data.node(path)));
});
