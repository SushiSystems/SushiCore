// test_graph.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData, plain} = require("./page_scripts.js");

const {Tree, Outline, VisibleGraph} = load(
  ["tree.js", "outline.js", "reduction.js", "graph.js"], ["Tree", "Outline", "VisibleGraph"],
);

const DATA = pageData(
  ["m/app/main.cpp", "m/app/b.cpp", "m/scene/s.cpp", "m/scene/t.cpp", "m/core/c.hpp", "m/core/d.hpp", "n/x.txt", "n/y.txt"],
  {"m/app": "executable", "m/scene": "library", "m/core": "library"},
  [
    ["m/app/main.cpp", "m/scene/s.cpp"], ["m/app/b.cpp", "m/scene/s.cpp"],
    ["m/scene/s.cpp", "m/core/c.hpp"], ["m/app/main.cpp", "m/core/c.hpp"],
    ["m/scene/s.cpp", "m/scene/t.cpp"],
  ],
);
const TREE = new Tree(DATA.repository, DATA.nodes, DATA.modules, DATA.includes);
const OUTLINE = new Outline(TREE, false);

/** Returns the edges drawn while the named folders are open, as path pairs with their counts. */
function edges(...open) {
  const opened = new Set([0, ...open.map(where => DATA.node(where))]);
  const graph = new VisibleGraph(OUTLINE, DATA, node => opened.has(node));
  return plain(graph.edges.map(e => [TREE.path[e.source], TREE.path[e.target], e.includes, e.implied])).sort();
}

test("closed folders hide every include inside them", () => {
  assert.deepEqual(edges(), []);
});

test("includes between two closed modules are one edge that counts them", () => {
  assert.deepEqual(edges("m"), [
    ["m/app", "m/core", 1, true],
    ["m/app", "m/scene", 2, false],
    ["m/scene", "m/core", 1, false],
  ]);
});

test("an open module's edges start at its files", () => {
  const drawn = edges("m", "m/app");
  assert.ok(drawn.some(([from, to]) => from === "m/app/main.cpp" && to === "m/scene"));
  assert.ok(!drawn.some(([from]) => from === "m/app"));
});

test("a node is as used as the number of edges into it", () => {
  const graph = new VisibleGraph(OUTLINE, DATA, node => node === 0 || node === DATA.node("m"));
  assert.equal(graph.users.get(DATA.node("m/core")), 2);
});
