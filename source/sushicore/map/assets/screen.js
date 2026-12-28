// screen.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Every view, by the name of the pane it draws in. Each is built as `new View(element, parts, handlers)`. */
const VIEWS = {map: MapView, focus: FocusView, matrix: MatrixView};

/** What is on the screen: the state, the views that draw it, the findings at the left and the panel. */
class Screen {
  /** Builds the views over the page's elements; `parts` are the tree, the data and the findings. */
  constructor(parts) {
    this.tree = parts.tree;
    this.data = parts.data;
    this.findings = parts.findings;
    this.list = new FindingsList(document.getElementById("findings"), this.tree, this.findings);
    this.panel = new Panel(document.getElementById("panel"), this.tree, this.data, this.findings);
    this.state = {
      selected: 0, selection: null, relations: null, spotlight: [], unplugged: new Set(), broken: new Set(),
      outline: new Outline(this.tree), graph: new ModuleGraph(this.tree, this.data),
    };
    this.view = "map";
    this.hovered = -1;
  }

  /** Builds the views; `handlers` are told what a person does in one. */
  open(handlers) {
    this.views = {};
    for (const [name, View] of Object.entries(VIEWS)) {
      const parts = {tree: this.tree, data: this.data, findings: this.findings};
      this.views[name] = new View(document.querySelector(`[data-pane="${name}"]`), parts, handlers);
    }
    this.rebuild();
  }

  /** Returns the view that is open. */
  current() { return this.views[this.view]; }

  /** Lays the open view out anew for a changed window, and the hidden ones when they are next opened. */
  rebuild() {
    this.stale = new Set(Object.keys(this.views));
    this.show(this.view);
    const {selected, spotlight} = this.state;
    if (selected) this.current().reveal([selected]);
    else if (spotlight.length === 1) this.current().reveal(spotlight[0].nodes);
  }

  /** Draws the open view and writes where the selection lies. */
  render() {
    this.current().render(this.state);
    document.getElementById("trail").innerHTML = trailOf(this.tree, this.state.outline, this.state.selected);
  }

  /** Opens a view, laid out for the window as it is now. */
  show(view) {
    this.view = view;
    for (const pane of document.querySelectorAll("[data-pane]")) pane.hidden = pane.dataset.pane !== view;
    for (const button of document.querySelectorAll("[data-view]")) button.classList.toggle("on", button.dataset.view === view);
    document.querySelector('header [data-do="focus"]').classList.toggle("on", view === "focus");
    if (view === "focus") this.panel.hide();
    if (this.stale.delete(view)) this.current().rebuild(this.state);
    this.render();
  }

  /** Lights the neighbours of the node under the pointer, else those of the selection. */
  hover(node) {
    if (node === this.hovered) return;
    this.hovered = node;
    const lights = node > 0 && !this.data.tiers.includes(node) && !this.tree.inside(this.state.selected || 0, node);
    this.state.relations = lights && !this.state.selected ? new Relations(this.tree, this.data, node) : this.state.selection;
    this.current().render(this.state);
  }

  /** Takes a node as the selection; a choice puts the spotlight out. */
  choose(node) {
    this.state.selected = node;
    this.state.selection = this.state.relations = node ? new Relations(this.tree, this.data, node) : null;
    this.light([], "", -1);
  }

  /** Lights findings and marks them in the list. */
  light(findings, rule, index) {
    this.state.spotlight = findings;
    this.list.show(rule, index);
  }

  /** Shows the selection in the panel, on a tab when one is given; the focus view has no panel. */
  explain(tab) {
    if (tab) this.panel.tab = tab;
    if (this.state.selected && this.view !== "focus") this.panel.show(this.state.selected, this.state);
    else this.panel.hide();
  }
}
