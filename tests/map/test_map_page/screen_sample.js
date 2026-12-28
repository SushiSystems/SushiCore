// screen_sample.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const {pageData} = require("./page_scripts.js");

/** The files of a small repository: `a` uses `b`. */
const DATA = pageData(["m/a/x.cpp", "m/b/y.hpp", "n.md"], {"m/a": "library", "m/b": "library"});

/** Returns a screen that keeps its state and writes down where it was sent; `Tree` and `Outline` are the page's. */
function sampleScreen(Tree, Outline) {
  const tree = new Tree("r", DATA.nodes, DATA.modules, []), seen = [];
  const screen = {
    tree, view: "map", seen,
    state: {selected: 0, spotlight: [], outline: new Outline(tree)},
    panel: {hide: () => {}, explain: finding => seen.push(finding.message)},
    findings: {all: [{rule: "r", nodes: [DATA.node("m/b")], message: "one"}], of: rule => rule === "r" ? screen.findings.all : []},
    current: () => ({reveal: nodes => seen.push([...nodes])}),
    show: view => { screen.view = view; },
    choose: node => { screen.state.selected = node; screen.state.spotlight = []; },
    light: findings => { screen.state.spotlight = findings; },
    explain: () => {}, render: () => {},
  };
  return screen;
}

module.exports = {DATA, sampleScreen};
