// journey.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** The way a person takes through the repository: where they go, where they were, how they step out. */
class Journey {
  /** Moves what a screen shows. */
  constructor(screen) {
    this.screen = screen;
    this.past = [];
    this.around = "map";
  }

  /** Returns what the buttons of the page that move are named for. */
  acts() {
    const {state} = this.screen;
    return {
      close: () => this.select(0), whole: () => this.whole(), back: () => this.back(),
      zoom: () => this.goTo(state.selected), focus: () => this.toggleFocus(),
      map: () => this.showOn("map", ""), docs: () => this.showOn("map", "docs"),
    };
  }

  /** Remembers the place before a step to another. */
  remember() { this.past.push([this.screen.view, this.screen.state.selected]); }

  /** Selects a tree node and shows it in the panel; node 0 is the repository and closes the panel. */
  select(node) {
    if (node !== this.screen.state.selected) this.remember();
    this.screen.choose(node);
    this.screen.explain();
    this.screen.render();
  }

  /** Selects a node and flies to it. */
  goTo(node) {
    this.select(node);
    this.screen.current().reveal([node]);
  }

  /** Shows the whole map with nothing selected. */
  whole() {
    this.screen.show("map");
    this.goTo(0);
  }

  /** Shows a node between its users and what it depends on. */
  focus(node) {
    if (node <= 0) return;
    this.remember();
    this.screen.choose(node);
    this.enterFocus();
  }

  /** Opens the focus on the selection or on the finding that is lit; pressed again it returns. */
  toggleFocus() {
    const {view, state} = this.screen, [finding] = state.spotlight;
    if (view === "focus") this.leaveFocus();
    else if (!state.selected && finding) this.focus(finding.nodes[0]);
    else {
      this.remember();
      this.enterFocus();
    }
  }

  /** Opens the focus and keeps the view it lies over. */
  enterFocus() {
    if (this.screen.view !== "focus") this.around = this.screen.view;
    this.screen.show("focus");
  }

  /** Returns to the view the focus was opened over, at the node it ended on. */
  leaveFocus() { this.showOn(this.around, ""); }

  /** Shows the selection on a view, with its panel on a tab. */
  showOn(view, tab) {
    this.screen.show(view);
    this.screen.explain(tab);
    if (this.screen.state.selected) this.screen.current().reveal([this.screen.state.selected]);
  }

  /** Goes back to the view and the selection before this one. */
  back() {
    const last = this.past.pop();
    if (!last) return;
    this.screen.choose(last[1]);
    this.screen.show(last[0]);
    this.screen.explain();
    this.screen.current().reveal([last[1]]);
  }

  /** Steps out once: out of the focus, to the map, to the folder above, or to the whole map. */
  stepOut() {
    const {view, state} = this.screen;
    if (view === "focus") this.leaveFocus();
    else if (view !== "map") this.screen.show("map");
    else if (state.selected) {
      const drawn = state.outline.stands[state.selected];
      this.goTo(Math.max(0, state.outline.parent.get(drawn)));
    } else this.whole();
  }
}
