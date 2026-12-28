// test_relations.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData, plain} = require("./page_scripts.js");

const {Tree, Relations, ModuleGraph} = load(["tree.js", "relations.js"], ["Tree", "Relations", "ModuleGraph"]);

const DATA = pageData(["m/a/x.cpp", "m/a/y.cpp", "m/b/b.hpp", "m/c/c.cpp"],
  {"m/a": "library", "m/b": "library", "m/c": "library"},
  [["m/a/x.cpp", "m/b/b.hpp"], ["m/a/y.cpp", "m/b/b.hpp"], ["m/c/c.cpp", "m/a/x.cpp"], ["m/a/x.cpp", "m/a/y.cpp"]]);
const TREE = new Tree("r", DATA.nodes, DATA.modules, DATA.includes);

/** Returns one side of a node as paths and counts. */
function ends(path, outgoing) {
  const rows = new Relations(TREE, DATA, DATA.node(path)).ends(outgoing);
  return plain(rows.map(({node, count, where}) => [TREE.path[node], count, where]));
}

test("a module's ends are whole modules with their includes added up", () => {
  assert.deepEqual(ends("m/a", true), [["m/b", 2, "m/a/x.cpp:1"]]);
  assert.deepEqual(ends("m/a", false), [["m/c", 1, "m/c/c.cpp:1"]]);
});

test("a file's ends are files, its own module's among them", () => {
  assert.deepEqual(ends("m/a/x.cpp", true).map(end => end[0]), ["m/a/y.cpp", "m/b/b.hpp"]);
});

test("a folder that holds both ends is never counted as one of them", () => {
  assert.equal(new Relations(TREE, DATA, DATA.node("m/a")).out.has(DATA.node("m")), false);
});

test("the module most others use weighs one and an unused one nothing", () => {
  const graph = new ModuleGraph(TREE, DATA);
  assert.equal(graph.between(DATA.node("m/a"), DATA.node("m/b")), 2);
  assert.equal(graph.between(DATA.node("m/b"), DATA.node("m/a")), undefined);
  assert.deepEqual([graph.weight(DATA.node("m/b")), graph.weight(DATA.node("m/c"))], [1, 0]);
});

test("a test is listed after the other users and adds nothing to the weight of what it tests", () => {
  const data = pageData(["a/a.cpp", "b/b.hpp", "tests/b/t.cpp", "tests/b/u.cpp"],
    {a: "library", b: "library", "tests/b": "test"},
    [["a/a.cpp", "b/b.hpp"], ["tests/b/t.cpp", "b/b.hpp"], ["tests/b/u.cpp", "b/b.hpp"]]);
  const tree = new Tree("r", data.nodes, data.modules, data.includes);
  const users = new Relations(tree, data, data.node("b")).ends(false);
  assert.deepEqual(plain(users.map(({node, count}) => [tree.path[node], count])), [["a", 1], ["tests/b", 2]]);
  assert.equal(new ModuleGraph(tree, data).users.get(data.node("b")), 1);
});
