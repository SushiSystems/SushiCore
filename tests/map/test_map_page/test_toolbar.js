// test_toolbar.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");

const {Toolbar} = load(["toolbar.js"], ["Toolbar"]);

/** Returns an element that keeps which classes are on. */
function element(dataset = {}) {
  const classes = new Set();
  return {
    classes, dataset, placeholder: "", textContent: "",
    classList: {toggle: (name, on) => { on ? classes.add(name) : classes.delete(name); }},
  };
}

/** Returns a toolbar over a page of fake elements, with the elements. */
function page() {
  const ids = {search: element(), problems: element(), tests: element()};
  const levels = [element({level: "zoom"}), element({level: "files"})];
  const toolbar = new Toolbar({getElementById: id => ids[id], querySelectorAll: () => levels});
  return {toolbar, ids, levels};
}

test("the repository is named in the search box and every kind of problem is counted", () => {
  const {toolbar, ids} = page();
  toolbar.describe("sample", {cycles: [1], undeclared: [1, 2], unused: [1, 2, 3]});
  assert.equal(ids.search.placeholder, "Search sample   ( / )");
  assert.equal(ids.problems.textContent, "Problems 6");
});

test("only the button of the held depth is marked", () => {
  const {toolbar, levels} = page();
  toolbar.showLevel("zoom");
  toolbar.showLevel("files");
  assert.deepEqual(levels.map(button => button.classes.has("on")), [false, true]);
});

test("a switch is marked while it is on", () => {
  const {toolbar, ids} = page();
  toolbar.showSwitch("tests", true);
  assert.equal(ids.tests.classes.has("on"), true);
  toolbar.showSwitch("tests", false);
  assert.equal(ids.tests.classes.has("on"), false);
});
