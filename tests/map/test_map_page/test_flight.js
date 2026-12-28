// test_flight.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");

let frames = [];
const {Camera, Flight} = load(["camera.js", "flight.js"], ["Camera", "Flight"], {
  requestAnimationFrame: step => frames.push(step), performance: {now: () => 0},
});

/** Runs the frames asked for so far at a time in milliseconds. */
function tick(time) {
  const due = frames;
  frames = [];
  for (const step of due) step(time);
}

test("a flight ends exactly at its goal", () => {
  const camera = new Camera(), flight = new Flight(camera, () => {});
  flight.to({scale: 4, tx: -30, ty: 12});
  tick(100);
  tick(10000);
  assert.deepEqual([camera.scale, camera.tx, camera.ty], [4, -30, 12]);
  assert.equal(frames.length, 0);
});

test("a flight that is stopped leaves the camera to the hand", () => {
  const camera = new Camera(), flight = new Flight(camera, () => {});
  flight.to({scale: 4, tx: 0, ty: 0});
  flight.stop();
  tick(10000);
  assert.equal(camera.scale, 1);
});
