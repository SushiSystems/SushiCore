// test_labels.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData} = require("./page_scripts.js");

const {Tree, Outline, Nest, Levels, VisibleGraph, Camera, Renderer} = load(
  ["tree.js", "outline.js", "nest.js", "levels.js", "reduction.js", "graph.js", "camera.js", "ink.js",
   "dots.js", "grounds.js", "edges.js", "labels.js", "renderer.js"],
  ["Tree", "Outline", "Nest", "Levels", "VisibleGraph", "Camera", "Renderer"],
  {window: {devicePixelRatio: 1}},
);

const FILES = [];
for (let i = 0; i < 24; i++) FILES.push(`m/core/a_long_file_name_${i}.cpp`);
FILES.push("m/scene/s.cpp", "m/scene/t.cpp", "README.md");
const DATA = pageData(FILES, {"m/core": "library", "m/scene": "library"});

/** A canvas that draws nothing and keeps the text written on it. */
function fakeCanvas(written) {
  const context = new Proxy({
    measureText: text => ({width: text.length * 6}),
    fillText: (text, x, y) => written.push({text, x, y, width: text.length * 6}),
  }, {get: (target, name) => name in target ? target[name] : () => {}, set: () => true});
  return {clientWidth: 1600, clientHeight: 900, width: 0, height: 0, getContext: () => context};
}

/** Draws the sample in a mode at its fitted view, or at a given scale, and returns the text written. */
function written(mode, scale) {
  const outline = new Outline(new Tree(DATA.repository, DATA.nodes, DATA.modules, DATA.includes), false);
  const nest = new Nest(outline, DATA.includes), camera = new Camera(), text = [];
  camera.set(camera.framing(nest.bounds(), 1600, 900));
  const levels = new Levels(outline, nest, camera.scale, mode);
  if (scale) camera.zoomAt(800, 450, scale / camera.scale);
  const graph = new VisibleGraph(outline, DATA, node => levels.isOpen(node, camera.scale));
  new Renderer(fakeCanvas(text), camera).draw({
    outline, nest, levels, graph, active: -1, selected: -1,
    unplugged: new Set(), broken: new Set(), arrows: false, allLinks: false,
  });
  return text;
}

test("the fitted view names the top folder and file and nothing inside them", () => {
  assert.deepEqual(written("zoom").map(line => line.text).sort(), ["README.md", "m"]);
});

test("no two names are written over each other", () => {
  const lines = written("files");
  assert.ok(lines.length > 2);
  for (let i = 0; i < lines.length; i++) {
    for (let j = i + 1; j < lines.length; j++) {
      const a = lines[i], b = lines[j];
      const apart = Math.abs(a.x - b.x) >= (a.width + b.width) / 2 || Math.abs(a.y - b.y) >= 15;
      assert.ok(apart, `${a.text} is written over ${b.text}`);
    }
  }
});

test("a file is named only once its circle is large enough on screen", () => {
  const small = written("files", 0.3).filter(line => line.text.endsWith(".cpp"));
  const large = written("files", 2).filter(line => line.text.endsWith(".cpp"));
  assert.equal(small.length, 0);
  assert.ok(large.length > 0);
});

test("an open folder is named once, as a heading", () => {
  const names = written("modules").map(line => line.text);
  assert.equal(names.filter(name => name === "m").length, 1);
});
