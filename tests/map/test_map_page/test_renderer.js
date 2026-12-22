// test_renderer.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData, plain} = require("./page_scripts.js");

const {Tree, Outline, Nest, Levels, VisibleGraph, Camera, Renderer} = load(
  ["tree.js", "outline.js", "nest.js", "levels.js", "reduction.js", "graph.js", "camera.js", "ink.js",
   "dots.js", "grounds.js", "edges.js", "labels.js", "renderer.js"],
  ["Tree", "Outline", "Nest", "Levels", "VisibleGraph", "Camera", "Renderer"],
  {window: {devicePixelRatio: 1}},
);

const DATA = pageData(["m/a.cpp", "n/b.cpp"]);
const context = new Proxy({measureText: () => ({width: 10})}, {
  get: (target, name) => name in target ? target[name] : () => {}, set: () => true,
});
const CANVAS = {clientWidth: 1600, clientHeight: 900, width: 0, height: 0, getContext: () => context};

/** Draws the fitted sample shifted by `dx` screen units and returns the names of what was listed. */
function listed(dx) {
  const outline = new Outline(new Tree(DATA.repository, DATA.nodes, DATA.modules, DATA.includes), false);
  const nest = new Nest(outline, DATA.includes), camera = new Camera(), renderer = new Renderer(CANVAS, camera);
  camera.set(camera.framing(nest.bounds(), 1600, 900));
  const levels = new Levels(outline, nest, camera.scale, "overview");
  camera.pan(dx, 0);
  const graph = new VisibleGraph(outline, DATA, node => levels.isOpen(node, camera.scale));
  renderer.draw({
    outline, nest, levels, graph, active: -1, selected: -1,
    unplugged: new Set(), broken: new Set(), arrows: false, allLinks: false,
  });
  return plain(renderer.drawn.map(item => outline.label.get(item.node)).sort());
}

test("an overview frame lists the top folders inside the window", () => {
  assert.deepEqual(listed(0), ["m", "n"]);
});

test("a node outside the window is left out of the frame", () => {
  assert.deepEqual(listed(100000), []);
});
