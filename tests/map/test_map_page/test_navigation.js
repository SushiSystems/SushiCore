// test_navigation.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, plain} = require("./page_scripts.js");

let frames = [];
const {Camera, Navigation} = load(["camera.js", "navigation.js"], ["Camera", "Navigation"], {
  requestAnimationFrame: step => frames.push(step),
  performance: {now: () => 0},
});

/** A map of one file, node 1, in a window of 1000 by 800. */
const PICTURE = {
  outline: {parent: new Map([[1, 0]]), children: new Map([[1, []]])},
  nest: {ax: [0, 30], ay: [0, 40], r: [100, 5], bounds: () => [-100, -100, 100, 100]},
  levels: {at: [0, Infinity], openScale: () => 0},
  width: 1000, height: 800,
};

/** Returns a camera at a scale with the navigation that moves it, and no frame waiting. */
function parts(scale) {
  frames = [];
  const camera = new Camera();
  camera.set({scale, tx: 0, ty: 0});
  return {camera, navigation: new Navigation(camera, () => PICTURE, () => {})};
}

/** Runs the waiting animation frames at a time in milliseconds. */
function run(now) {
  for (const step of frames.splice(0)) step(now);
}

/** Returns where a camera stands, to the thousandth. */
function view(camera) { return plain([camera.scale, camera.tx, camera.ty].map(n => Math.round(n * 1000) / 1000)); }

test("a flight ends on the view it was asked to reach", () => {
  const {camera, navigation} = parts(1);
  navigation.fly({scale: 2, tx: 10, ty: 20});
  run(420);
  assert.deepEqual(view(camera), [2, 10, 20]);
  assert.equal(frames.length, 0);
});

test("a stopped flight moves the camera no further", () => {
  const {camera, navigation} = parts(1);
  navigation.fly({scale: 2, tx: 10, ty: 20});
  navigation.stop();
  run(420);
  assert.deepEqual(view(camera), [1, 0, 0]);
  assert.equal(frames.length, 0);
});

test("a file is framed no smaller than it can be read, in the middle of the window", () => {
  const {navigation} = parts(0.5);
  assert.deepEqual(plain(navigation.framed(1)), {scale: 1.1, tx: 500 - 30 * 1.1, ty: 400 - 40 * 1.1});
});

test("opening no node flies to the whole map", () => {
  const {camera, navigation} = parts(5);
  const whole = camera.framing([-100, -100, 100, 100], 1000, 800);
  navigation.open(-1);
  run(420);
  assert.deepEqual(view(camera), [whole.scale, whole.tx, whole.ty]);
});
