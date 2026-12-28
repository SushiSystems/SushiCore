// findings.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const SEVERITIES = ["violation", "waste", "advice"];

/** What the rules found, filed by rule, by node and by pair of nodes. */
class Findings {
  /** Files the findings of the page's data. */
  constructor(tree, data) {
    this.tree = tree;
    this.rules = data.rules;
    this.all = data.findings;
    this.card = new Map(data.rules.map(rule => [rule.name, rule]));
    this.byNode = new Map();
    this.pairs = new Map();
    for (const finding of this.open()) {
      for (const node of finding.nodes) this.file(this.byNode, node, finding);
      for (const [from, to] of this.pairsOf(finding)) this.file(this.pairs, `${from}>${to}`, finding);
    }
  }

  /** Returns the dependencies a finding is about: from its first node, and from each it shows a line of. */
  pairsOf({nodes, where}) {
    const sources = new Set(where.map(([file]) => this.tree.owner[file]));
    return nodes.flatMap((from, i) => i === 0 && nodes.length === 2 || sources.has(from)
      ? nodes.filter(to => to !== from).map(to => [from, to]) : []);
  }

  /** Adds a finding to the list a map keeps under a key. */
  file(map, key, finding) {
    if (!map.has(key)) map.set(key, []);
    map.get(key).push(finding);
  }

  /** Returns the findings the owner has not accepted. */
  open() { return this.all.filter(finding => !finding.accepted); }

  /** Returns the findings the owner keeps on purpose. */
  kept() { return this.all.filter(finding => finding.accepted); }

  /** Returns the open findings of one rule. */
  of(rule) { return this.open().filter(finding => finding.rule === rule); }

  /** Returns the findings that name a node, or that point at a line of it when it is a file. */
  at(node) {
    if (this.tree.kind[node] !== FILE) return this.byNode.get(node) || [];
    return this.open().filter(finding => finding.where.some(([file]) => file === node));
  }

  /** Returns the severity of a finding. */
  severity(finding) { return this.card.get(finding.rule).severity; }

  /** Returns the most urgent severity among findings, or an empty string for none. */
  worst(findings) {
    const found = new Set(findings.map(finding => this.severity(finding)));
    return SEVERITIES.find(severity => found.has(severity)) || "";
  }

  /** Returns the most urgent severity of a dependency between two nodes. */
  between(from, to) { return this.worst(this.pairs.get(`${from}>${to}`) || []); }

  /** Returns a finding as the text an agent is handed: what, where, why and what to do. */
  brief(finding) {
    const card = this.card.get(finding.rule), tree = this.tree;
    return [`[${card.name}] ${card.title}`, finding.message,
      ...finding.nodes.map(node => `module: ${tree.path[node]}`),
      ...finding.where.map(([file, line]) => `at: ${tree.path[file]}:${line}`),
      `why: ${card.why}`, `do: ${card.remedy}`].join("\n");
  }

  /** Returns the entry of `tools/accepted_findings.toml` that would accept a finding, its reason left to write. */
  acceptance({rule, names}) {
    return `[[accepted]]\nrule = ${JSON.stringify(rule)}\nnames = ${JSON.stringify(names)}\nreason = ""\n`;
  }
}
