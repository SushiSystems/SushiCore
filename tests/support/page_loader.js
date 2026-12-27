// page_loader.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

/** Returns what runs scripts of the folder `assets` in a context of their own. */
function pageLoader(assets) {
  /** Runs the named page scripts and returns the named declarations. */
  return (files, names, globals = {}) => {
    const context = vm.createContext({console, ...globals});
    const source = files.map(file => fs.readFileSync(path.join(assets, file), "utf8")).join("\n");
    return vm.runInContext(`"use strict";\n${source}\n;({${names.join(", ")}})`, context);
  };
}

module.exports = {pageLoader};
