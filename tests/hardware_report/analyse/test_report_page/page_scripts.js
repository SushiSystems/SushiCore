// page_scripts.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const path = require("node:path");
const {pageLoader} = require("../../../support/page_loader.js");

const load = pageLoader(path.resolve(__dirname, "../../../../source/sushicore/hardware_report/analyse/assets"));

/** Returns one row as the page receives it. */
function row(operation, size, share, rest = {}) {
  return {kernel: `${operation} FLOAT32 (level1)`, dtype: "FLOAT32", size, share, rate: 1, unit: "GB/s", ...rest};
}

/** Returns one device as the page receives it. */
function device(label, rows, rest = {}) {
  return {label, rows, facts: {}, characteristics: [], programs: [], skips: [], ...rest};
}

module.exports = {load, row, device};
