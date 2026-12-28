// findings_list.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** The list of rules at the left: what each found, why it matters and what to do about it. */
class FindingsList {
  /** Writes the list once; `element` is where it goes. */
  constructor(element, tree, findings) {
    this.element = element;
    this.tree = tree;
    this.findings = findings;
    this.element.innerHTML = SEVERITIES.map(severity => this.group(severity)).join("") + this.kept();
  }

  /** Returns the rules of one severity, those that found nothing on one line at the end. */
  group(severity) {
    const rules = this.findings.rules.filter(rule => rule.severity === severity);
    const found = rules.filter(rule => this.findings.of(rule.name).length);
    const clean = rules.filter(rule => !found.includes(rule));
    const total = found.reduce((sum, rule) => sum + this.findings.of(rule.name).length, 0);
    return `<h3><i class="mark ${severity}">${MARK[severity]}</i>${severity} <span>${total}</span></h3>`
      + found.map(rule => this.rule(rule)).join("")
      + (clean.length ? `<details class="clean"><summary>${clean.length} ${clean.length === 1 ? "check" : "checks"} found nothing</summary>`
        + clean.map(rule => `<p>${escapeHtml(rule.title)}</p>`).join("") + `</details>` : "");
  }

  /** Returns the accepted findings, each with its reason, or nothing when there are none. */
  kept() {
    const kept = this.findings.kept();
    if (!kept.length) return "";
    return `<h3>accepted <span>${kept.length}</span></h3><details class="clean"><summary>Kept on purpose</summary>`
      + kept.map(finding => this.row(finding, finding.accepted)).join("") + `</details>`;
  }

  /** Returns one finding as a row, with a line below its message. */
  row(finding, below) {
    return `<button class="row" data-finding="${this.findings.all.indexOf(finding)}"><b>${escapeHtml(finding.message)}</b>`
      + (below ? `<small>${escapeHtml(below)}</small>` : "") + `</button>`;
  }

  /** Returns one rule with its findings folded away. */
  rule(rule) {
    const rows = this.findings.of(rule.name).map(finding =>
      this.row(finding, finding.where.length ? this.place(finding) : ""));
    return `<details data-rule="${rule.name}"><summary>${escapeHtml(rule.title)}<span class="count">${rows.length}</span></summary>`
      + `<p>${escapeHtml(rule.why)}</p><p><b>What to do.</b> ${escapeHtml(rule.remedy)}</p>${rows.join("")}</details>`;
  }

  /** Returns the first line that shows a finding, and how many more there are. */
  place({where: [[file, line], ...more]}) {
    return `${this.tree.path[file]}:${line}` + (more.length ? `  and ${more.length} more` : "");
  }

  /** Marks the rule and the finding that are spotlighted and folds the other rules. */
  show(rule, finding) {
    for (const one of this.element.querySelectorAll("[data-rule]")) one.open = one.dataset.rule === rule;
    for (const row of this.element.querySelectorAll("[data-finding]")) {
      row.classList.toggle("on", Number(row.dataset.finding) === finding);
    }
  }
}
