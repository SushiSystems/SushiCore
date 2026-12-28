// test_trail.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData} = require("./page_scripts.js");

const {Tree, Outline, trailOf} = load(["tree.js", "outline.js", "markdown.js", "trail.js"], ["Tree", "Outline", "trailOf"]);

test("the trail leads from the repository to the node and names it last", () => {
  const data = pageData(["m/a/x.cpp", "m/b/y.cpp"], {"m/a": "library", "m/b": "library"});
  const tree = new Tree("repo", data.nodes, data.modules, []);
  const trail = trailOf(tree, new Outline(tree), data.node("m/a/x.cpp"));
  assert.equal(trail.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim(), "repo / m / a / x.cpp");
  assert.match(trail, /<b>x\.cpp<\/b>$/);
});
