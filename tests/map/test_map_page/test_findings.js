// test_findings.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load, pageData} = require("./page_scripts.js");

const {Tree, Findings} = load(["tree.js", "findings.js"], ["Tree", "Findings"]);

const DATA = pageData(["a/x.cpp", "b/y.hpp"], {a: "library", b: "library"});
const [A, B, X] = [DATA.node("a"), DATA.node("b"), DATA.node("a/x.cpp")];
DATA.rules = [{name: "cut", severity: "advice", title: "Cut", why: "w", remedy: "r"},
  {name: "reach", severity: "violation", title: "Reach", why: "w2", remedy: "r2"}];
DATA.findings = [{rule: "cut", nodes: [A], message: "one", where: [], names: ["a"], accepted: ""},
  {rule: "reach", nodes: [A, B], message: "two", where: [[X, 7]], names: ["a", "b"], accepted: ""}];
const FINDINGS = new Findings(new Tree("r", DATA.nodes, DATA.modules, []), DATA);

test("a module is marked with the most urgent of its findings", () => {
  assert.equal(FINDINGS.worst(FINDINGS.at(A)), "violation");
  assert.equal(FINDINGS.worst([]), "");
});

test("a pair is marked in the direction of the dependency only", () => {
  assert.deepEqual([FINDINGS.between(A, B), FINDINGS.between(B, A)], ["violation", ""]);
});

test("a circle is marked in every direction it shows a line of", () => {
  const circle = {rule: "reach", nodes: [A, B], message: "", where: [[X, 1], [DATA.node("b/y.hpp"), 1]]};
  const findings = new Findings(new Tree("r", DATA.nodes, DATA.modules, []), {rules: DATA.rules, findings: [circle]});
  assert.deepEqual([findings.between(A, B), findings.between(B, A)], ["violation", "violation"]);
});

test("a file has the findings that point at a line of it", () => assert.equal(FINDINGS.at(X).length, 1));

test("the text for an agent holds the place, the reason and the remedy", () => {
  assert.equal(FINDINGS.brief(DATA.findings[1]),
    "[reach] Reach\ntwo\nmodule: a\nmodule: b\nat: a/x.cpp:7\nwhy: w2\ndo: r2");
});

test("an accepted finding marks nothing and is listed apart", () => {
  const kept = {...DATA.findings[1], accepted: "on purpose"};
  const findings = new Findings(new Tree("r", DATA.nodes, DATA.modules, []), {rules: DATA.rules, findings: [kept]});
  assert.deepEqual([findings.at(A).length, findings.between(A, B), findings.of("reach").length, findings.kept().length],
    [0, "", 0, 1]);
});

test("the accepting entry names the rule and what the finding is told apart by", () => {
  assert.equal(FINDINGS.acceptance(DATA.findings[1]),
    '[[accepted]]\nrule = "reach"\nnames = ["a","b"]\nreason = ""\n');
});
