// test_focus_page.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData} = require("./page_scripts.js");

const {Tree, Findings, Relations, FocusPage} = load(
  ["tree.js", "relations.js", "ink.js", "markdown.js", "findings.js", "focus_page.js"],
  ["Tree", "Findings", "Relations", "FocusPage"]);

const USERS = Array.from({length: 20}, (_, i) => `u/m${i}`);
const DATA = pageData(["b/b.hpp", ...USERS.map(path => `${path}/x.cpp`)],
  Object.fromEntries([...USERS, "b"].map(path => [path, "library"])), USERS.map(path => [`${path}/x.cpp`, "b/b.hpp"]));
Object.assign(DATA, {briefs: {}, rules: [], findings: []});
const TREE = new Tree("r", DATA.nodes, DATA.modules, DATA.includes);

/** Returns the page of a module, with every user of it or only the first ones. */
function page(path, isWhole) {
  const node = DATA.node(path), written = new FocusPage({tree: TREE, data: DATA, findings: new Findings(TREE, DATA)});
  return written.html(node, new Relations(TREE, DATA, node), {in: isWhole, out: false});
}

/** Returns how many rows of a side a page holds. */
function rows(html, side) { return html.split(`data-side="${side}"`).length - 1; }

test("a long side shows its first rows and offers the rest", () => {
  assert.equal(rows(page("b", false), "in"), 14);
  assert.match(page("b", false), /data-more="in">Show 6 more</);
  assert.equal(rows(page("b", true), "in"), 20);
  assert.doesNotMatch(page("b", true), /data-more/);
});

test("a user stands at the left of what it uses, and the card names the file others include", () => {
  assert.deepEqual([rows(page("u/m0", false), "in"), rows(page("u/m0", false), "out")], [0, 1]);
  assert.match(page("b", false), /b\.hpp<span class="count">20</);
});
