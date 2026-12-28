// sheet.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const MODULE_BOX = 40, FLAT_BOX = 25, FILE_BOX = 28, SMALL_BOX = 15;
const GAP = 5, HEAD = 25, ROOM = 7;
/** A folder with this many boxes takes the whole width of its sheet. */
const BAND_BOXES = 10;
/** How far the boxes of an unfinished line are stretched. */
const LOOSE_STRETCH = 1.25, FULL_STRETCH = 1.7;

/**
 * Lays one drawn node out as rows of boxes in reading order. A folder is laid open inside the
 * sheet; what `closed` accepts stays one box, and what `minor` accepts goes beside a heading.
 * A flat sheet has modules of one line, wide enough for the whole name in small letters.
 */
class Sheet {
  /** Keeps the outline, the reading order, the two questions asked about a child and the shape. */
  constructor(outline, order, closed, minor, flat = false) {
    this.outline = outline;
    this.order = order;
    this.closed = closed;
    this.minor = minor;
    this.flat = flat;
    this.sorted = new Map();
  }

  /** Returns the placed boxes of a node and their height, laid out for a width. */
  lay(node, width) {
    const boxes = [];
    const height = this.fill(node, 0, 0, width, boxes);
    return {boxes, width, height};
  }

  /** Returns the layout of a node that shows largest in an area. */
  best(node, areaWidth, areaHeight) {
    let found = null, most = 0;
    for (let width = 260; width < 9000; width *= 1.07) {
      const laid = this.lay(node, width), scale = Math.min(areaWidth / width, areaHeight / laid.height);
      if (scale > most) [found, most] = [laid, scale];
    }
    return found;
  }

  /** Places the children of a node below its heading and returns the height they take with it. */
  fill(node, left, top, width, boxes) {
    const children = this.children(node), inner = width - 2 * ROOM;
    const beside = children.filter(child => this.minor(child, node));
    this.fillHeading(node, beside, left, top, width, boxes);
    let y = top + HEAD, line = [];
    const flush = full => {
      if (!line.length) return;
      y += this.fillLine(line, left + ROOM, y, inner, full, boxes) + GAP;
      line = [];
    };
    for (const child of children) {
      if (this.minor(child, node)) continue;
      const wanted = this.closed(child) ? this.boxWidth(child) : this.openWidth(child, inner);
      if (!this.closed(child) && wanted >= inner) {
        flush(false);
        y += this.fillOpen(child, left + ROOM, y, inner, boxes) + GAP;
        continue;
      }
      const taken = line.reduce((sum, one) => sum + one.width + GAP, 0);
      if (line.length && taken + wanted > inner) flush(true);
      line.push({node: child, width: Math.min(wanted, inner)});
    }
    flush(false);
    return y - top - GAP + ROOM;
  }

  /** Places the minor children small at the right end of a heading. */
  fillHeading(node, beside, left, top, width, boxes) {
    if (!beside.length) return;
    const name = 9 * this.outline.label.get(node).length + 90;
    const each = Math.min(84, Math.max(1, (width - name) / beside.length));
    beside.forEach((child, i) => {
      const x = left + width - ROOM - (beside.length - i) * each;
      boxes.push({node: child, x, y: top + 6, w: Math.max(1, each - 4), h: SMALL_BOX, open: false});
    });
  }

  /** Places one line, its closed boxes stretched toward the width, and returns its height. */
  fillLine(line, left, top, width, full, boxes) {
    const solid = line.filter(one => !this.closed(one.node)).reduce((sum, one) => sum + one.width, 0);
    const loose = line.filter(one => this.closed(one.node)).reduce((sum, one) => sum + one.width, 0);
    const room = width - solid - GAP * (line.length - 1);
    const stretch = loose ? Math.max(1, Math.min(full ? FULL_STRETCH : LOOSE_STRETCH, room / loose)) : 1;
    let x = left, tallest = 0;
    for (const {node, width: wanted} of line) {
      const closed = this.closed(node), w = closed ? wanted * stretch : wanted;
      const h = closed ? this.boxHeight(node) : this.fillOpen(node, x, top, w, boxes);
      if (closed) boxes.push({node, x, y: top, w, h, open: false});
      tallest = Math.max(tallest, h);
      x += w + GAP;
    }
    return tallest;
  }

  /** Places a folder laid open, before what it holds, and returns its height. */
  fillOpen(node, x, y, w, boxes) {
    const box = {node, x, y, w, h: 0, open: true};
    boxes.push(box);
    box.h = this.fill(node, x, y, w, boxes);
    return box.h;
  }

  /** Returns the children of a node in reading order. */
  children(node) {
    if (!this.sorted.has(node)) this.sorted.set(node, this.order.children(node));
    return this.sorted.get(node);
  }

  /** Returns the width a closed box asks for: a module's name is written on two lines, or on one when flat. */
  boxWidth(node) {
    const label = this.outline.label.get(node);
    if (!this.isModule(node)) return Math.min(210, Math.max(64, 6.6 * label.length + 20));
    if (this.flat) return Math.min(240, Math.max(60, 9 * label.length + 14));
    const longest = Math.max(...label.split(/(?<=[_\-./])/).map(part => part.length));
    return Math.min(150, Math.max(58, 7.4 * Math.max(longest, label.length / 2) + 16));
  }

  /** Returns the height of a closed box. */
  boxHeight(node) { return !this.isModule(node) ? FILE_BOX : this.flat ? FLAT_BOX : MODULE_BOX; }

  /** Returns the width a folder laid open asks for, the whole width when it holds many boxes. */
  openWidth(node, width) {
    if (this.boxesIn(node) >= BAND_BOXES) return width;
    const inner = width - 2 * ROOM, children = this.children(node).filter(child => !this.minor(child, node));
    const widths = children.map(child => GAP + (this.closed(child) ? this.boxWidth(child) : this.openWidth(child, inner)));
    const total = widths.reduce((sum, one) => sum + one, 0), lines = Math.ceil(Math.sqrt(total / 320));
    const heading = 8 * this.outline.label.get(node).length + 60;
    return Math.min(width, Math.max(heading, ...widths, total / lines * 1.12) + 2 * ROOM);
  }

  /** Returns how many closed boxes a folder laid open shows at every depth. */
  boxesIn(node) {
    return this.children(node).filter(child => !this.minor(child, node))
      .reduce((sum, child) => sum + (this.closed(child) ? 1 : this.boxesIn(child)), 0);
  }

  /** Returns whether a drawn node is a module. */
  isModule(node) { return this.outline.tree.kind[node] === MODULE; }
}
