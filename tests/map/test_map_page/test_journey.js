// test_journey.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");
const {DATA, sampleScreen} = require("./screen_sample.js");

const {Tree, Outline, Journey} = load(["tree.js", "outline.js", "journey.js"], ["Tree", "Outline", "Journey"]);

const [M, A, B] = ["m", "m/a", "m/b"].map(path => DATA.node(path));

/** Returns a journey at its start and the screen it moves. */
function start() {
  const screen = sampleScreen(Tree, Outline);
  return {screen, journey: new Journey(screen)};
}

/** Returns the open view and the selection. */
function place({view, state}) { return [view, state.selected]; }

test("the focus opens over any view and closes back to it at the node it ended on", () => {
  for (const view of ["map", "matrix"]) {
    const {screen, journey} = start();
    screen.show(view);
    journey.goTo(A);
    journey.toggleFocus();
    assert.deepEqual(place(screen), ["focus", A]);
    journey.focus(B);
    journey.toggleFocus();
    assert.deepEqual(place(screen), [view, B]);
  }
});

test("with nothing selected the focus opens on the finding that is lit", () => {
  const {screen, journey} = start();
  screen.light(screen.findings.all);
  journey.toggleFocus();
  assert.deepEqual(place(screen), ["focus", B]);
});

test("back returns through every step to the start", () => {
  const {screen, journey} = start();
  journey.goTo(A);
  journey.focus(B);
  journey.back();
  assert.deepEqual(place(screen), ["map", A]);
  journey.back();
  journey.back();
  assert.deepEqual(place(screen), ["map", 0]);
});

test("each step out leaves one thing: the focus, the matrix, then a folder at a time", () => {
  const {screen, journey} = start(), seen = [];
  screen.show("matrix");
  journey.focus(A);
  for (let i = 0; i < 4; i++) {
    journey.stepOut();
    seen.push(place(screen));
  }
  assert.deepEqual(seen, [["matrix", A], ["map", A], ["map", M], ["map", 0]]);
});

test("a step out with nothing selected puts the lit findings out", () => {
  const {screen, journey} = start();
  screen.light(screen.findings.all);
  journey.stepOut();
  assert.equal(screen.state.spotlight.length, 0);
});
