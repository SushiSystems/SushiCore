// test_format.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");

const {Format} = load(["format.js"], ["Format"]);

test("a rate is written with a letter for its thousands", () => {
  assert.deepEqual([12900, 2.58e13, 950, 0.25].map(Format.compact), ["12.9K", "25.8T", "950", "0.25"]);
});

test("a rate with a unit takes a space before its prefix", () => {
  assert.deepEqual([3.4e13, 8.6e11, 12].map(value => Format.rate(value, "B/s")), ["34 TB/s", "860 GB/s", "12 B/s"]);
});

test("a row's size is whole, or a whole number of Ki or Mi", () => {
  assert.deepEqual([1024, 86528, 262144, 2 ** 24, 1000003].map(Format.size), ["1024", "86528", "256Ki", "16Mi", "1M"]);
});

test("a size in bytes takes a binary unit", () => {
  assert.deepEqual([512, 4096, 3 * 2 ** 20].map(Format.bytes), ["512 B", "4 KiB", "3 MiB"]);
});

test("a time takes the largest unit above one", () => {
  assert.deepEqual([2, 0.0125, 9.168e-6, 3e-10].map(Format.seconds), ["2 s", "12.5 ms", "9.17 us", "0.3 ns"]);
});

test("a small share keeps a digit", () => {
  assert.deepEqual([0.034, 0.5, 1.301].map(Format.percent), ["3.4%", "50%", "130%"]);
  assert.deepEqual([0, 0.000321, 0.0094].map(Format.percent), ["0%", "0.03%", "0.9%"]);
});

test("a value that is not known is a dash", () => {
  assert.deepEqual([Format.compact, Format.rate, Format.bytes, Format.seconds, Format.percent].map(write => write(null)),
    ["–", "–", "–", "–", "–"]);
});
