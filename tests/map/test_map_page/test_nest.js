// test_nest.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData, plain} = require("./page_scripts.js");

const {Tree, Outline, Nest} = load(["tree.js", "outline.js", "nest.js"], ["Tree", "Outline", "Nest"]);

/** Returns two modules of many files and one of few, the first two including each other's files. */
function sample() {
  const files = [];
  for (let i = 0; i < 30; i++) files.push(`m/alpha/a${i}.cpp`);
  for (let i = 0; i < 12; i++) files.push(`m/beta/b${i}.cpp`);
  files.push("m/gamma/g.cpp", "m/gamma/h.cpp", "README.md");
  return pageData(files, {"m/alpha": "library", "m/beta": "library", "m/gamma": "library"},
    [["m/alpha/a0.cpp", "m/gamma/g.cpp"]]);
}

/** Returns the placed circles of the data. */
function nestOf(data) {
  const outline = new Outline(new Tree(data.repository, data.nodes, data.modules, data.includes), false);
  return new Nest(outline, data.includes);
}

test("siblings do not overlap", () => {
  const nest = nestOf(sample());
  for (const node of nest.outline.nodes) {
    const children = nest.outline.children.get(node);
    for (let i = 0; i < children.length; i++) {
      for (let j = i + 1; j < children.length; j++) {
        const a = children[i], b = children[j];
        const gap = Math.hypot(nest.ax[a] - nest.ax[b], nest.ay[a] - nest.ay[b]);
        assert.ok(gap >= nest.r[a] + nest.r[b] - 1, `${a} and ${b} overlap by ${nest.r[a] + nest.r[b] - gap}`);
      }
    }
  }
});

test("a circle holds the circles of its children", () => {
  const nest = nestOf(sample());
  for (const node of nest.outline.nodes) {
    for (const child of nest.outline.children.get(node)) {
      const gap = Math.hypot(nest.ax[child] - nest.ax[node], nest.ay[child] - nest.ay[node]);
      assert.ok(gap + nest.r[child] <= nest.r[node] + 0.001);
    }
  }
});

test("the same outline is placed the same way every time", () => {
  assert.deepEqual(plain(Array.from(nestOf(sample()).ax)), plain(Array.from(nestOf(sample()).ax)));
});

test("a dragged node takes everything below it along", () => {
  const data = sample(), nest = nestOf(data);
  const folder = data.node("m/beta"), file = data.node("m/beta/b3.cpp");
  const before = nest.ax[file];
  nest.place(new Map([[folder, [500, 0]]]));
  assert.ok(Math.abs(nest.ax[file] - before - 500) < 1e-9);
});
