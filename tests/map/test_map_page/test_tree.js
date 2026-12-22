// test_tree.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData} = require("./page_scripts.js");

const {Tree, MODULE} = load(["tree.js"], ["Tree", "MODULE"]);

/** Returns the tree of the data. */
function treeOf(data) { return new Tree(data.repository, data.nodes, data.modules, data.includes); }

test("a folder counts the files anywhere below it", () => {
  const data = pageData(["a/x.cpp", "a/b/y.cpp", "z.md"]);
  assert.equal(treeOf(data).files[data.node("a")], 2);
});

test("a folder of included code that no module owns becomes a module", () => {
  const data = pageData(["core/a.cpp", "extra/b.hpp"], {core: "library"}, [["core/a.cpp", "extra/b.hpp"]]);
  const tree = treeOf(data);
  assert.equal(tree.kind[data.node("extra")], MODULE);
  assert.equal(tree.owner[data.node("extra/b.hpp")], data.node("extra"));
});

test("a repository whose only modules are tests makes a module of every folder with a file", () => {
  const data = pageData(["src/a.py", "tests/test_a.py"], {tests: "test"});
  const tree = treeOf(data);
  assert.equal(tree.kind[data.node("src")], MODULE);
  assert.equal(tree.isTest(data.node("tests/test_a.py")), true);
});
