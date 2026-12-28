// test_unplug.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData, plain} = require("./page_scripts.js");

const {Tree, unplugImpact} = load(["tree.js", "unplug.js"], ["Tree", "unplugImpact"]);

const DATA = pageData(["a/x.cpp", "a/y.cpp", "b/z.hpp", "c/w.cpp"], {a: "library", b: "library", c: "library"},
  [["a/x.cpp", "b/z.hpp"], ["a/y.cpp", "b/z.hpp"], ["c/w.cpp", "a/x.cpp"]]);
DATA.links = [[DATA.node("c"), DATA.node("b"), "c/CMakeLists.txt:1"]];
const TREE = new Tree("r", DATA.nodes, DATA.modules, DATA.includes);

/** Returns what still needs some folders that are taken out. */
function impact(...folders) {
  const {broken, ...counts} = unplugImpact(TREE, DATA, new Set(folders.map(path => DATA.node(path))));
  return {broken: plain([...broken]).map(node => TREE.path[node]).sort(), ...plain(counts)};
}

test("a module that is out breaks who includes it and who declares it", () => {
  assert.deepEqual(impact("b"), {broken: ["a", "c"], includes: 2, files: 2, lines: 1});
});

test("modules that leave together do not hold each other", () => {
  assert.deepEqual(impact("a", "b", "c"), {broken: [], includes: 0, files: 0, lines: 0});
});
