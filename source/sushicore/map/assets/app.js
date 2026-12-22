// app.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** How long a flight to a node takes, in milliseconds. */
const FLIGHT_TIME = 420;
/** The part of the window's smaller side the radius of a node flown into takes. */
const FRAMED_SHARE = 0.44;
/** The scale a file is read at. */
const FILE_SCALE = 1.1;

/** The window: holds what is shown and selected, and draws only when something changes. */
class App {
  /** Builds the parts over the page's elements and data. */
  constructor(data) {
    this.data = data;
    this.tree = new Tree(data.repository, data.nodes, data.modules, data.includes);
    this.camera = new Camera();
    this.canvas = document.getElementById("canvas");
    this.renderer = new Renderer(this.canvas, this.camera);
    this.panel = new Panel(document.getElementById("panel"), this.tree, data);
    this.arrangement = new Arrangement(this.tree, () => window.localStorage);
    this.mode = "zoom";
    this.tests = false;
    this.allLinks = false;
    this.arrows = false;
    this.selected = 0;
    this.hovered = -1;
    this.unplugged = new Set();
    this.broken = new Set();
    this.flight = null;
    this.pending = false;
  }

  /** Shows the first picture. */
  start() {
    document.getElementById("search").placeholder = `Search ${this.tree.repository}   ( / )`;
    const p = this.data.problems;
    const problems = p.cycles.length + p.undeclared.length + p.unused.length;
    document.getElementById("problems").textContent = `Problems ${problems}`;
    this.rebuild();
    listenToControls(this);
    this.camera.set(this.whole());
    this.redraw();
  }

  /** Builds and places the drawn tree. */
  rebuild() {
    this.outline = new Outline(this.tree, this.tests);
    this.nest = new Nest(this.outline, this.data.includes.concat(this.data.links));
    this.nest.place(this.arrangement.offsets());
    this.hovered = -1;
    this.relevel();
  }

  /** Reads anew the scale each node opens at, which depends on the size of the window. */
  relevel() {
    const fit = this.whole().scale;
    this.levels = new Levels(this.outline, this.nest, fit, this.mode);
    this.camera.limit(fit * 0.5, Math.max(8, fit * 400));
    this.graph = null;
    for (const button of document.querySelectorAll("[data-level]")) {
      button.classList.toggle("on", button.dataset.level === this.mode);
    }
    this.redraw();
  }

  /** Returns the view that shows the whole map in the part of the window the panel leaves. */
  whole() { return this.camera.framing(this.nest.bounds(), this.openWidth(), this.canvas.clientHeight); }

  /** Returns the width of the canvas the panel leaves uncovered. */
  openWidth() { return this.canvas.clientWidth - this.panel.element.offsetWidth; }

  /** Returns what the renderer draws, the edges folded again when a node has opened or closed. */
  scene() {
    const scale = this.camera.scale, stage = this.levels.stage(scale);
    if (!this.graph || stage !== this.stage) {
      this.stage = stage;
      this.graph = new VisibleGraph(this.outline, this.data, node => this.levels.isOpen(node, scale));
    }
    const selected = this.shown(this.selected);
    return {
      outline: this.outline, nest: this.nest, levels: this.levels, graph: this.graph,
      selected, active: this.hovered >= 0 ? this.hovered : selected, unplugged: this.unplugged,
      broken: this.broken, arrows: this.arrows, allLinks: this.allLinks,
    };
  }

  /** Returns the drawn node that shows a tree node at this scale, or -1. */
  shown(node) {
    if (!node || !this.graph) return -1;
    const drawn = this.outline.stands[node];
    return drawn < 0 ? -1 : this.graph.representative(drawn) || -1;
  }

  /** Asks for one frame. */
  redraw() {
    if (this.pending) return;
    this.pending = true;
    requestAnimationFrame(() => {
      this.pending = false;
      this.renderer.draw(this.scene());
    });
  }

  /** Returns the tree node under a screen point, or -1. */
  at(x, y) { return this.graph ? this.renderer.nodeAt(this.scene(), x, y) : -1; }

  /** Returns whether a node can be dragged: a dot can, the circle of an open node pans the map. */
  movable(node) {
    return node > 0 && !(this.outline.children.get(node).length && this.levels.isOpen(node, this.camera.scale));
  }

  /** Lights the node under the pointer, or none. */
  hover(node) {
    if (node === this.hovered) return;
    this.hovered = node;
    this.redraw();
  }

  /** Selects a clicked node; the empty canvas closes the panel. */
  pick(node) { this.select(Math.max(0, node)); }

  /** Flies into a double-clicked node; the empty canvas shows the whole map. */
  open(node) {
    if (node > 0) this.fly(this.framed(node));
    else this.showAll();
  }

  /** Moves a dragged node under the pointer, inside its folder. */
  drag(node, x, y) {
    const [wx, wy] = this.camera.toWorld(x, y);
    this.arrangement.move(node, wx - this.nest.ax[node], wy - this.nest.ay[node]);
    this.nest.place(this.arrangement.offsets());
    this.redraw();
  }

  /** Keeps where a dragged node was let go. */
  drop() { this.arrangement.save(); }

  /** Shifts the picture under a drag of the background. */
  pan(dx, dy) {
    this.flight = null;
    this.camera.pan(dx, dy);
    this.redraw();
  }

  /** Zooms about a screen point. */
  zoom(x, y, factor) {
    this.flight = null;
    this.camera.zoomAt(x, y, factor);
    this.redraw();
  }

  /** Returns the view that shows a drawn node: opened when it holds others, else close enough to read. */
  framed(node) {
    const up = this.outline.parent.get(node);
    const above = up > 0 && Number.isFinite(this.levels.at[up]) ? this.levels.openScale(up) : 0;
    const holds = this.outline.children.get(node).length > 0 && Number.isFinite(this.levels.at[node]);
    const side = Math.min(this.openWidth(), this.canvas.clientHeight);
    const scale = holds
      ? Math.max(this.levels.openScale(node), FRAMED_SHARE * side / this.nest.r[node])
      : Math.max(above, FILE_SCALE, this.camera.scale);
    return this.camera.centred(this.nest.ax[node], this.nest.ay[node], scale, this.openWidth(), this.canvas.clientHeight);
  }

  /** Moves the view to another one over a short time. */
  fly(goal) {
    const from = {scale: this.camera.scale, tx: this.camera.tx, ty: this.camera.ty};
    const flight = this.flight = {};
    const began = performance.now();
    const step = now => {
      if (this.flight !== flight) return;
      const raw = Math.min(1, Math.max(0, (now - began) / FLIGHT_TIME));
      this.camera.set(this.camera.between(from, goal, 1 - Math.pow(1 - raw, 3)));
      this.redraw();
      if (raw < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  /** Flies back to the whole map. */
  showAll() { this.fly(this.whole()); }

  /** Holds the map at one depth, or lets the zoom choose it again. */
  showLevel(mode) {
    this.mode = mode;
    this.relevel();
  }

  /** Switches the test modules on or off. */
  showTests(on) {
    this.setTests(on);
    this.rebuild();
    if (this.selected) this.refreshPanel();
  }

  /** Remembers the tests switch and shows it on its button. */
  setTests(on) {
    this.tests = on;
    document.getElementById("tests").classList.toggle("on", on);
  }

  /** Switches the lines a longer path hides on or off. */
  showAllLinks(on) {
    this.allLinks = on;
    this.redraw();
  }

  /** Switches the arrow heads of every line on or off. */
  showArrows(on) {
    this.arrows = on;
    this.redraw();
  }

  /** Forgets how far nodes were dragged. */
  resetPlaces() {
    this.arrangement.clear();
    this.nest.place(this.arrangement.offsets());
    this.redraw();
  }

  /** Selects a tree node and shows it in the panel; node 0 is the repository and closes the panel. */
  select(node) {
    this.selected = node;
    if (node) this.refreshPanel();
    else this.panel.hide();
    this.redraw();
  }

  /** Shows one tab of the panel, opening the panel when it is closed. */
  showTab(tab) {
    this.panel.tab = tab;
    this.refreshPanel();
  }

  /** Shows the selection again in the panel. */
  refreshPanel() {
    this.panel.show(this.selected, this.unplugged, node => this.tests || !this.tree.isTest(node));
  }

  /** Selects a node and flies to it, switching the tests on when it is one of them. */
  reveal(node) {
    if (this.outline.stands[node] < 0) {
      this.setTests(true);
      this.rebuild();
    }
    this.select(node);
    const drawn = this.outline.stands[node];
    if (drawn > 0) this.fly(this.framed(drawn));
  }

  /** Follows a link of the panel to a node; a page is shown on the docs tab. */
  follow(node) {
    if (this.tree.kind[node] === FILE && this.tree.path[node].endsWith(".md")) this.panel.tab = "docs";
    this.reveal(node);
  }

  /** Unplugs a node or plugs it back in, and says what still needs what is out. */
  plug(node) {
    if (node && !this.unplugged.delete(node)) this.unplugged.add(node);
    const impact = unplugImpact(this.tree, this.data, this.unplugged);
    this.broken = impact.broken;
    showImpact(document.getElementById("banner"), this.tree, this.unplugged, impact, () => {
      this.unplugged.clear();
      this.plug(0);
    });
    if (this.selected) this.refreshPanel();
    this.redraw();
  }

  /** Steps back once: out of the panel, then out to the whole map. */
  back() {
    if (!this.panel.element.hidden) this.select(0);
    else this.showAll();
  }
}

new App(JSON.parse(document.getElementById("data").textContent)).start();
