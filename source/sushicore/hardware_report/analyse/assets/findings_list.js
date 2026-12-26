// findings_list.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const SEVERITIES = {broken: ["✕", "Broken"], slow: ["▼", "Slow"], note: ["i", "Worth knowing"]};
/** The findings of one severity drawn at first. */
const FINDINGS_SHOWN = 8;

/** Lists what the rules found, the broken first. */
class FindingsList {
  /** Keeps the data; `choose` receives the kernel of a finding that is clicked. */
  constructor(data, choose) {
    this.data = data;
    this.choose = choose;
  }

  /** Returns one block per severity that has a finding. */
  render() {
    const findings = this.data.findings();
    if (!findings.length) return Dom.html("p", {class: "empty"}, "The rules found nothing.");
    return Dom.html("div", {class: "findings"}, Object.entries(SEVERITIES).map(([severity, [mark, name]]) => {
      const chosen = findings.filter(finding => finding.severity === severity);
      if (!chosen.length) return "";
      const rest = chosen.slice(FINDINGS_SHOWN);
      return Dom.html("section", {class: severity},
        Dom.html("h3", {}, Dom.html("i", {"aria-hidden": "true"}, mark), `${name}: ${chosen.length}`),
        Dom.html("ul", {}, chosen.slice(0, FINDINGS_SHOWN).map(finding => this.line(finding))),
        rest.length ? Dom.html("details", {}, Dom.html("summary", {}, `${rest.length} more`),
          Dom.html("ul", {}, rest.map(finding => this.line(finding)))) : "");
    }));
  }

  /** Returns one finding; its subject opens the kernel when it names one. */
  line(finding) {
    const known = this.data.devices.some(device => device.kernels.has(finding.subject));
    return Dom.html("li", {},
      known ? Dom.html("button", {click: () => this.choose(finding.subject)}, finding.subject)
        : Dom.html("b", {}, finding.subject),
      ` ${finding.message} `, Dom.html("small", {}, `${finding.device} · ${finding.rule}`));
  }
}
