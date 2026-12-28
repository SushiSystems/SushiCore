// test_spotlight.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");
const {DATA, sampleScreen} = require("./screen_sample.js");

const {Tree, Outline, Spotlight} = load(["tree.js", "outline.js", "spotlight.js"], ["Tree", "Outline", "Spotlight"]);

test("a rule lights its findings and an empty name puts them out", () => {
  const screen = sampleScreen(Tree, Outline), spotlight = new Spotlight(screen);
  spotlight.rule("r");
  assert.equal(screen.state.spotlight.length, 1);
  spotlight.rule("");
  assert.equal(screen.state.spotlight.length, 0);
});

test("a finding chosen in the focus is shown on the map, explained and brought into sight", () => {
  const screen = sampleScreen(Tree, Outline);
  screen.show("focus");
  screen.choose(DATA.node("m/a"));
  new Spotlight(screen).finding(0);
  assert.deepEqual([screen.view, screen.state.selected], ["map", 0]);
  assert.deepEqual(screen.seen, ["one", [DATA.node("m/b")]]);
});
