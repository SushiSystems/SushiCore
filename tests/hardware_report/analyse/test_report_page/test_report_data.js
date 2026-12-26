// test_report_data.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, row, device} = require("./page_scripts.js");

const {ReportData} = load(["report_data.js"], ["ReportData"]);

const DEVICES = [
  device("Alpha", [row("Dot", 64, 0.2), row("Dot", 8, 0.9), row("Axpy", 8, 0.6), row("Sort", 8, null)]),
  device("Beta", [row("Axpy", 8, 0.1)], {skips: [{kernel: "Dot FLOAT32 (level1)", reason: "no fp16"}]}),
];
const sample = (devices = DEVICES, findings = []) => new ReportData({devices, findings});

test("a pick chooses the row that stands for a kernel", () => {
  const data = sample();
  const sizes = ["largest", "worst", "best"].map(pick => data.cell("Dot FLOAT32 (level1)", data.devices[0], pick).size);
  assert.deepEqual(sizes, [64, 64, 8]);
});

test("the kernel furthest from its ceiling on any shown device leads, and an unjudged one is last", () => {
  assert.deepEqual(Array.from(sample().kernels("", "largest", "share")),
    ["Axpy FLOAT32 (level1)", "Dot FLOAT32 (level1)", "Sort FLOAT32 (level1)"]);
});

test("a hidden device does not order the kernels", () => {
  const data = sample();
  data.toggle(1);
  assert.equal(data.kernels("", "largest", "share")[0], "Dot FLOAT32 (level1)");
});

test("a search keeps the kernels that hold the text", () => {
  assert.deepEqual(Array.from(sample().kernels(" SORT ", "largest", "name")), ["Sort FLOAT32 (level1)"]);
});

test("the last shown device stays", () => {
  const data = sample();
  data.toggle(0);
  data.toggle(1);
  assert.deepEqual(data.active().map(one => one.label), ["Beta"]);
});

test("a colour follows its device and is never used twice", () => {
  const colours = sample(Array.from({length: 10}, (_, i) => device(`d${i}`, []))).devices.map(one => one.colour);
  assert.equal(new Set(colours.slice(0, 8)).size, 8);
  assert.deepEqual(Array.from(colours.slice(8)), ["var(--ink-2)", "var(--ink-2)"]);
});

test("a missing cell says whether the device skipped it", () => {
  const data = sample();
  assert.equal(data.absence("Dot FLOAT32 (level1)", data.devices[1]), "skipped: no fp16");
  assert.equal(data.absence("Sort FLOAT32 (level1)", data.devices[1]), "not measured");
});

test("a finding about a hidden device is hidden, and one about an unmeasured device stays", () => {
  const data = sample(DEVICES, [{device: "Alpha"}, {device: "Beta"}, {device: "Gamma"}]);
  data.toggle(1);
  assert.deepEqual(data.findings().map(one => one.device), ["Alpha", "Gamma"]);
});

test("a curve goes from the smallest size to the largest", () => {
  const measured = [64, 8].map(size => ({name: "upload", dtype: null, size, value: size * 2}));
  const data = sample([device("Alpha", [], {characteristics: measured})]);
  assert.deepEqual(data.curve(data.devices[0], "upload").map(point => point.x), [8, 64]);
});

test("the largest size speaks for a property that has sizes, and a property without one for itself", () => {
  const measured = [["copy", 64, 5], ["copy", 8, 9], ["launch", null, 3]]
    .map(([name, size, value]) => ({name, dtype: null, size, value}));
  const data = sample([device("Alpha", [], {characteristics: measured})]);
  assert.deepEqual(["copy", "launch", "none"].map(name => data.largest(data.devices[0], name)), [5, 3, null]);
});
