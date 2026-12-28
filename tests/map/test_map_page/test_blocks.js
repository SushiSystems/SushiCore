// test_blocks.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData, plain} = require("./page_scripts.js");

const {Tree, Outline, Blocks} = load(
  ["tree.js", "outline.js", "layers.js", "sheet.js", "blocks.js"], ["Tree", "Outline", "Blocks"]);

const FILES = ["README.md", "docs/a.md", "docs/b.md"], MODULES = {};
for (let m = 0; m < 24; m++) {
  MODULES[`modules/tier${m % 2}/part_${m}`] = "library";
  for (let f = 0; f < 9; f++) FILES.push(`modules/tier${m % 2}/part_${m}/${f % 3 ? "source" : "include"}/file_${m}_${f}.cpp`);
}
const DATA = pageData(FILES, MODULES);

/** Returns the blocks of the sample laid out for a window. */
function sample() {
  const outline = new Outline(new Tree("r", DATA.nodes, DATA.modules, DATA.includes));
  return new Blocks(outline, [], [], 1200, 800);
}

/** Returns whether two boxes share more than an edge. */
function overlap(a, b) {
  return a.x + a.w > b.x + 1e-6 && b.x + b.w > a.x + 1e-6 && a.y + a.h > b.y + 1e-6 && b.y + b.h > a.y + 1e-6;
}

/** Returns whether a box lies in another. */
function within(inner, outer) {
  return inner.x >= outer.x - 1e-6 && inner.y >= outer.y - 1e-6
    && inner.x + inner.w <= outer.x + outer.w + 1e-6 && inner.y + inner.h <= outer.y + outer.h + 1e-6;
}

test("no two modules overlap and each lies in its tier", () => {
  const blocks = sample(), modules = plain(blocks.modules());
  assert.equal(modules.length, 24);
  const boxes = modules.map(node => blocks.boxOf(node));
  assert.equal(boxes.some((a, i) => boxes.slice(i + 1).some(b => overlap(a, b))), false);
  assert.equal(modules.every(node => within(blocks.boxOf(node), blocks.boxOf(blocks.outline.parent.get(node)))), true);
});

test("a file is placed in its module before the module was ever opened", () => {
  const blocks = sample(), file = DATA.node("modules/tier0/part_2/source/file_2_1.cpp");
  assert.equal(within(blocks.boxOf(file), blocks.boxOf(DATA.node("modules/tier0/part_2"))), true);
});

test("the map takes the shape of the window it is laid out for", () => {
  const {w, h} = sample().boxOf(0);
  assert.ok(w / h > 1 && w / h < 2.4, `${w} by ${h}`);
});

test("a folder without a module stays one closed box", () => {
  assert.equal(sample().boxOf(DATA.node("docs")).open, false);
});
