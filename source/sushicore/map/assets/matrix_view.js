// matrix_view.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const MATRIX_LEFT = 150, MATRIX_TOP = 120, MATRIX_ROOM = 24;

/** Every dependency between modules as one square: the row uses the column. */
class MatrixView {
  /** Keeps the canvas, its tooltip and what is told of a choice. */
  constructor(element, {tree, data, findings}, handlers) {
    this.element = element;
    this.canvas = element.querySelector("canvas");
    this.tip = element.querySelector(".tip");
    this.tree = tree;
    this.data = data;
    this.findings = findings;
    this.camera = new Camera();
    this.modules = [];
    this.over = null;
    listenToPointer(this.canvas, {
      at: (x, y) => this.at(x, y),
      hover: (node, x, y) => this.point(x, y),
      select: node => handlers.select(node),
      open: handlers.focus,
      pan: (dx, dy) => { this.camera.pan(dx, dy); this.draw(); },
      zoom: (x, y, factor) => { this.camera.zoomAt(x, y, factor); this.draw(); },
    });
  }

  /** Takes the modules in the reading order of the map without the tests, one map unit to a module. */
  rebuild(state) {
    if (!this.modules.length) {
      const order = new ReadingOrder(state.outline, this.data.includes.concat(this.data.links), this.data.tiers);
      this.modules = order.modules().filter(node => !this.tree.isTest(node));
    }
    const width = this.canvas.clientWidth - MATRIX_LEFT - MATRIX_ROOM, height = this.canvas.clientHeight - MATRIX_TOP - MATRIX_ROOM;
    const scale = Math.max(1, Math.min(width, height, 34 * this.modules.length) / Math.max(1, this.modules.length));
    this.camera.limit(scale * 0.8, Math.max(40, scale));
    this.camera.set({scale, tx: MATRIX_LEFT, ty: MATRIX_TOP});
  }

  /** Brings the row of the first of some nodes into the window. */
  reveal([node = 0]) {
    const at = this.modules.indexOf(this.tree.owner[node]);
    if (at < 0) return;
    const y = this.camera.toScreen(0, at)[1];
    if (y < MATRIX_TOP || y > this.canvas.clientHeight - 40) this.camera.pan(0, this.canvas.clientHeight / 2 - y);
    this.draw();
  }

  /** Draws a state. */
  render(state) {
    this.state = state;
    this.draw();
  }

  /** Draws the squares, the borders of the folders, the names and the cross under the pointer. */
  draw() {
    if (!this.state) return;
    const context = this.canvas.getContext("2d"), [width, height] = fitCanvas(this.canvas, context);
    const size = this.camera.scale, count = this.modules.length, [left, top] = this.camera.toScreen(0, 0);
    context.clearRect(0, 0, width, height);
    context.save();
    context.beginPath();
    context.rect(MATRIX_LEFT, MATRIX_TOP, width, height);
    context.clip();
    context.fillStyle = "#232323";
    context.fillRect(left, top, size * count, size * count);
    this.drawFolders(context, left, top, size);
    this.drawCross(context, left, top, size, width, height);
    const lit = new Set(this.state.spotlight.filter(f => f.nodes.length === 2).map(f => `${f.nodes[0]}>${f.nodes[1]}`));
    this.modules.forEach((row, i) => this.modules.forEach((column, j) => {
      const includes = this.state.graph.between(row, column);
      if (includes === undefined) return;
      const severity = this.findings.between(row, column);
      const dim = lit.size && !lit.has(`${row}>${column}`);
      context.globalAlpha = dim ? 0.15 : severity ? 1 : 0.35 + 0.65 * Math.min(1, Math.log1p(includes) / 5);
      context.fillStyle = severity ? INK[severity] : INK.out;
      const inset = size > 8 ? 1 : 0;
      context.fillRect(left + j * size + inset, top + i * size + inset, Math.max(1, size - 2 * inset), Math.max(1, size - 2 * inset));
    }));
    context.restore();
    context.globalAlpha = 1;
    this.drawNames(context, left, top, size, width, height);
  }

  /** Frames the modules of one folder on the diagonal, and shades the diagonal itself. */
  drawFolders(context, left, top, size) {
    for (const {from, to} of this.folders()) {
      context.fillStyle = "rgba(255,255,255,0.04)";
      context.fillRect(left + from * size, top + from * size, (to - from) * size, (to - from) * size);
      context.strokeStyle = "rgba(255,255,255,0.2)";
      context.lineWidth = 1;
      context.strokeRect(left + from * size, top + from * size, (to - from) * size, (to - from) * size);
    }
    context.fillStyle = "rgba(255,255,255,0.16)";
    this.modules.forEach((_, i) => context.fillRect(left + i * size, top + i * size, size, size));
  }

  /** Shades the row and the column of the pointer, or of the selected module. */
  drawCross(context, left, top, size, width, height) {
    const selected = this.modules.indexOf(this.tree.owner[this.state.selected]);
    const [row, column] = this.over || [selected, selected];
    context.fillStyle = "rgba(255,255,255,0.10)";
    if (row >= 0) context.fillRect(MATRIX_LEFT, top + row * size, width, size);
    if (column >= 0) context.fillRect(left + column * size, MATRIX_TOP, size, height);
  }

  /** Writes the module names when a row has room for one, else the names of their folders. */
  drawNames(context, left, top, size, width, height) {
    const near = size >= 11;
    const names = near ? this.modules.map((node, i) => ({text: this.tree.label(node), from: i, to: i + 1}))
      : this.folders().filter(one => (one.to - one.from) * size >= 13);
    context.font = `${near ? Math.min(12, size) : 12}px ${FONT}`;
    context.fillStyle = INK.muted;
    context.textBaseline = "middle";
    for (const {text, from, to} of names) {
      const middle = (from + to) / 2 * size, y = top + middle, x = left + middle;
      context.textAlign = "right";
      if (y > MATRIX_TOP && y < height) context.fillText(clipped(context, text, MATRIX_LEFT - 20), MATRIX_LEFT - 8, y);
      if (x < MATRIX_LEFT || x > width) continue;
      context.save();
      context.translate(x, MATRIX_TOP - 8);
      context.rotate(-Math.PI / 3);
      context.textAlign = "left";
      context.fillText(clipped(context, text, MATRIX_TOP), 0, 0);
      context.restore();
    }
  }

  /** Returns the runs of modules that lie in one folder, as first and last place and name. */
  folders() {
    const found = [];
    this.modules.forEach((node, i) => {
      const path = this.tree.path[this.tree.parent[node]], last = found[found.length - 1];
      if (last && last.path === path) last.to = i + 1;
      else found.push({path, text: path.split("/").pop() || "/", from: i, to: i + 1});
    });
    return found;
  }

  /** Returns the row and the column under a screen point, or null. */
  cell(x, y) {
    if (x < MATRIX_LEFT || y < MATRIX_TOP) return null;
    const [column, row] = this.camera.toWorld(x, y).map(Math.floor), count = this.modules.length;
    return row >= 0 && column >= 0 && row < count && column < count ? [row, column] : null;
  }

  /** Returns the module of the row under a screen point, or -1. */
  at(x, y) {
    const cell = this.cell(x, y);
    return cell ? this.modules[cell[0]] : -1;
  }

  /** Shows the pair under the pointer in the tooltip. */
  point(x, y) {
    this.over = x === undefined ? null : this.cell(x, y);
    this.tip.hidden = !this.over;
    if (this.over) {
      const [row, column] = this.over.map(at => this.modules[at]), includes = this.state.graph.between(row, column);
      const relation = includes === undefined ? "does not depend on" : "depends on";
      const how = includes === undefined ? "" : includes ? `${includes} includes` : "declared in CMake, no include";
      this.tip.innerHTML = `<b>${escapeHtml(this.tree.label(row))}</b> ${relation} <b>${escapeHtml(this.tree.label(column))}</b>`
        + (how ? `<br>${how}` : "");
      this.tip.style.left = `${Math.min(x + 14, this.canvas.clientWidth - 280)}px`;
      this.tip.style.top = `${Math.min(y + 16, this.canvas.clientHeight - 60)}px`;
    }
    this.draw();
  }
}
