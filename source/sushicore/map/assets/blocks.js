// blocks.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** The smallest scale of the whole map at which a module has room for a name on two lines. */
const TWO_LINES_FROM = 0.55;

/**
 * Where every drawn node lies on the map: rows of modules under their folders, and inside each
 * module a sheet of its folders and files, laid out when it is first asked for.
 */
class Blocks {
  /** Lays the whole map out for an area; `edges` are pairs of tree nodes. */
  constructor(outline, edges, tiers, width, height) {
    this.outline = outline;
    this.box = new Map();
    this.sheets = new Map();
    this.units = new Map();
    this.order = new ReadingOrder(outline, edges, tiers);
    const tree = outline.tree, holds = this.holdingModules();
    const sheet = flat => new Sheet(outline, this.order, node => !holds.has(node),
      (node, parent) => parent !== 0 && tree.kind[node] !== MODULE && !holds.has(node), flat);
    this.inside = new Sheet(outline, this.order,
      node => tree.kind[node] === MODULE || !outline.children.get(node).length, () => false);
    let laid = sheet(false).best(0, width, height);
    if (Math.min(width / laid.width, height / laid.height) < TWO_LINES_FROM) laid = sheet(true).best(0, width, height);
    this.box.set(0, {x: 0, y: 0, w: laid.width, h: laid.height, unit: 1, open: true});
    this.keep(0, laid, 0, 0, 1);
  }

  /** Returns the nodes with a module somewhere below them. */
  holdingModules() {
    const {nodes, parent, tree} = this.outline, found = new Set();
    for (const node of nodes) {
      if (tree.kind[node] !== MODULE) continue;
      for (let up = parent.get(node); up >= 0; up = parent.get(up)) found.add(up);
    }
    return found;
  }

  /** Returns the nodes drawn in the sheet of a node, laying it out the first time. */
  within(node) {
    if (this.sheets.has(node)) return this.sheets.get(node);
    const own = this.box.get(node);
    if (!this.outline.children.get(node).length) return [];
    const laid = this.inside.best(node, own.w, own.h);
    const unit = Math.min(own.w / laid.width, own.h / laid.height);
    return this.keep(node, laid, own.x + (own.w - laid.width * unit) / 2, own.y, unit);
  }

  /** Keeps a layout shifted and scaled into its place on the map, and returns its nodes. */
  keep(node, laid, x, y, unit) {
    for (const one of laid.boxes) {
      this.box.set(one.node, {
        x: x + one.x * unit, y: y + one.y * unit, w: one.w * unit, h: one.h * unit, unit, open: one.open,
      });
    }
    const nodes = laid.boxes.map(one => one.node);
    this.sheets.set(node, nodes);
    this.units.set(node, unit);
    return nodes;
  }

  /** Returns the box of a drawn node, laying out the sheets above it first. */
  boxOf(node) {
    if (!this.box.has(node)) {
      const above = [];
      for (let up = this.outline.parent.get(node); !this.box.has(up); up = this.outline.parent.get(up)) above.push(up);
      const holder = above.length ? above[above.length - 1] : node;
      this.within(this.sheetAbove(holder));
      return this.boxOf(node);
    }
    return this.box.get(node);
  }

  /** Returns the node whose sheet a drawn node lies in: the nearest one above it that is no open folder. */
  sheetAbove(node) {
    let up = this.outline.parent.get(node);
    while (up > 0 && this.box.has(up) && this.box.get(up).open) up = this.outline.parent.get(up);
    return up;
  }

  /** Returns how large the letters of a node's heading are drawn, against those of the whole map. */
  headingUnit(node) { return this.units.has(node) ? this.units.get(node) : this.box.get(node).unit; }

  /** Returns the modules in reading order. */
  modules() { return this.sheets.get(0).filter(node => this.outline.tree.kind[node] === MODULE); }
}
