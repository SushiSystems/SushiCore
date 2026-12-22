// test_outline.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData, plain} = require("./page_scripts.js");

const {Tree, Outline} = load(["tree.js", "outline.js"], ["Tree", "Outline"]);

/** Returns the drawn tree of the data. */
function outlineOf(data, tests = false) {
  return new Outline(new Tree(data.repository, data.nodes, data.modules, data.includes), tests);
}

/** Returns the names of the drawn children of a drawn node. */
function namesBelow(outline, node) {
  return plain(outline.children.get(node).map(child => outline.label.get(child))).sort();
}

test("test modules and folders that hold only them are left out until asked for", () => {
  const data = pageData(["core/a.cpp", "core/b.cpp", "tests/core/test_a.cpp"], {core: "library", "tests/core": "test"});
  assert.deepEqual(namesBelow(outlineOf(data), 0), ["core"]);
  assert.equal(outlineOf(data).stands[data.node("tests/core/test_a.cpp")], -1);
  assert.equal(namesBelow(outlineOf(data, true), 0).length, 2);
});

test("a folder that holds one folder is joined to it under the outer name", () => {
  const data = pageData(["include/Sushi/core/a.hpp", "include/Sushi/core/b.hpp", "other/a.cpp", "other/b.cpp", "README.md"],
    {other: "library"});
  const outline = outlineOf(data);
  assert.deepEqual(namesBelow(outline, 0), ["README.md", "include", "other"]);
  assert.equal(outline.stands[data.node("include")], data.node("include/Sushi/core"));
});

test("a folder that only leads to a module is named with the module", () => {
  const data = pageData(["cli/tool/a.py", "cli/tool/b.py", "README.md"], {"cli/tool": "library"});
  assert.deepEqual(namesBelow(outlineOf(data), 0), ["README.md", "cli/tool"]);
});

test("a module that holds one module stays apart from it", () => {
  const data = pageData(["a/b/x.cpp", "a/b/y.cpp", "README.md"], {a: "library", "a/b": "library"});
  const outline = outlineOf(data);
  assert.deepEqual(namesBelow(outline, data.node("a")), ["b"]);
});
