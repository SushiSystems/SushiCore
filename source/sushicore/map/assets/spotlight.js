// spotlight.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Lights what the rules found, a whole rule or one finding at a time. */
class Spotlight {
  /** Lights findings on a screen. */
  constructor(screen) { this.screen = screen; }

  /** Returns what the buttons of the panel that explains a finding are named for. */
  acts() {
    const lit = () => this.screen.state.spotlight[0], {findings} = this.screen;
    return {
      copy: () => navigator.clipboard.writeText(findings.brief(lit())),
      accept: () => navigator.clipboard.writeText(findings.acceptance(lit())),
    };
  }

  /** Lights everything one rule found, or nothing for an empty name. */
  rule(name) {
    const {screen} = this;
    this.clear();
    screen.light(name ? screen.findings.of(name) : [], name, -1);
    if (name) screen.current().reveal([]);
    screen.render();
  }

  /** Lights one finding, shows all of it and explains it in the panel. */
  finding(index) {
    const {screen} = this, finding = screen.findings.all[index];
    this.clear();
    screen.light([finding], finding.rule, index);
    screen.panel.explain(finding);
    screen.current().reveal(finding.nodes);
    screen.render();
  }

  /** Puts the selection away and leaves the focus, which shows one node alone. */
  clear() {
    this.screen.choose(0);
    this.screen.panel.hide();
    if (this.screen.view === "focus") this.screen.show("map");
  }
}
