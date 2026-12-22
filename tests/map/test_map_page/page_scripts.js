// page_scripts.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const ASSETS = path.resolve(__dirname, "../../../source/sushicore/map/assets");

/** Runs the named page scripts in a context of their own and returns the named declarations. */
function load(files, names, globals = {}) {
  const context = vm.createContext({console, ...globals});
  const source = files.map(file => fs.readFileSync(path.join(ASSETS, file), "utf8")).join("\n");
  return vm.runInContext(`"use strict";\n${source}\n;({${names.join(", ")}})`, context);
}

/** Returns the page's data for files given by path, with modules by folder path and include pairs. */
function pageData(files, modules = {}, includes = []) {
  const rows = [[-1, "", 0]], index = new Map([["", 0]]);
  const nodeOf = (where, kind) => {
    let found = index.get(where);
    if (found !== undefined) return found;
    const cut = where.lastIndexOf("/");
    const parent = nodeOf(cut < 0 ? "" : where.slice(0, cut), 0);
    found = rows.length;
    index.set(where, found);
    rows.push([parent, where.slice(cut + 1), kind]);
    return found;
  };
  for (const file of files) nodeOf(file, 2);
  const declared = Object.entries(modules).map(([folder, kind]) => {
    const node = nodeOf(folder, 0);
    rows[node][2] = 1;
    return {node, kind, targets: []};
  });
  return {
    repository: "sample",
    nodes: rows,
    modules: declared,
    includes: includes.map(([from, to]) => [index.get(from), index.get(to), 1]),
    links: [],
    node: where => index.get(where),
  };
}

/** Returns a value of the scripts' context as plain data, for comparing. */
function plain(value) { return JSON.parse(JSON.stringify(value)); }

module.exports = {load, pageData, plain};
