// page_scripts.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const ASSETS = path.resolve(__dirname, "../../../../source/sushicore/hardware_report/analyse/assets");

/** Runs the named page scripts in a context of their own and returns the named declarations. */
function load(files, names, globals = {}) {
  const context = vm.createContext({console, ...globals});
  const source = files.map(file => fs.readFileSync(path.join(ASSETS, file), "utf8")).join("\n");
  return vm.runInContext(`"use strict";\n${source}\n;({${names.join(", ")}})`, context);
}

/** Returns one row as the page receives it. */
function row(operation, size, share, rest = {}) {
  return {kernel: `${operation} FLOAT32 (level1)`, dtype: "FLOAT32", size, share, rate: 1, unit: "GB/s", ...rest};
}

/** Returns one device as the page receives it. */
function device(label, rows, rest = {}) {
  return {label, rows, facts: {}, characteristics: [], programs: [], skips: [], ...rest};
}

module.exports = {load, row, device};
