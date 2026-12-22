// test_levels.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData} = require("./page_scripts.js");

const {Tree, Outline, Nest, Levels, Camera} = load(
  ["tree.js", "outline.js", "nest.js", "levels.js", "camera.js"],
  ["Tree", "Outline", "Nest", "Levels", "Camera"],
);

const FILES = [];
for (let i = 0; i < 20; i++) FILES.push(`m/core/source/c${i}.cpp`, `m/scene/source/s${i}.cpp`);
FILES.push("m/core/README.md", "m/scene/README.md", "README.md");
const DATA = pageData(FILES, {"m/core": "library", "m/scene": "library"});

/** Returns the thresholds of the sample in a window of 1600 by 900, and the scale of its fit. */
function levelsOf(mode) {
  const outline = new Outline(new Tree(DATA.repository, DATA.nodes, DATA.modules, DATA.includes), false);
  const nest = new Nest(outline, DATA.includes);
  const fit = new Camera().framing(nest.bounds(), 1600, 900).scale;
  return {outline, fit, levels: new Levels(outline, nest, fit, mode)};
}

test("the fitted view opens the root alone", () => {
  const {outline, fit, levels} = levelsOf("zoom");
  const open = outline.nodes.filter(node => outline.children.get(node).length && levels.isOpen(node, fit));
  assert.deepEqual(Array.from(open), [0]);
});

test("zooming in opens the top folder, then the module, then its folder", () => {
  const {levels} = levelsOf("zoom");
  const at = where => levels.at[DATA.node(where)];
  assert.ok(at("m") < at("m/core") && at("m/core") < at("m/core/source"));
});

test("a node opens gradually from its threshold", () => {
  const {levels} = levelsOf("zoom"), node = DATA.node("m/core"), at = levels.at[node];
  assert.equal(levels.openness(node, at), 0);
  assert.equal(levels.openness(node, levels.openScale(node)), 1);
  assert.equal(levels.isOpen(node, at), false);
});

test("the modules mode opens what holds a module and keeps the modules closed", () => {
  const {levels, fit} = levelsOf("modules");
  assert.equal(levels.isOpen(DATA.node("m"), fit), true);
  assert.equal(levels.isOpen(DATA.node("m/core"), 100), false);
});

test("the files mode opens everything and the overview the root alone", () => {
  assert.equal(levelsOf("files").levels.isOpen(DATA.node("m/core/source"), 0.001), true);
  assert.equal(levelsOf("overview").levels.isOpen(DATA.node("m"), 100), false);
});

test("the stage changes only when a node opens", () => {
  const {levels} = levelsOf("zoom"), first = levels.steps[1];
  assert.equal(levels.stage(first * 0.999), levels.stage(first * 0.998));
  assert.notEqual(levels.stage(first * 0.999), levels.stage(first));
});
