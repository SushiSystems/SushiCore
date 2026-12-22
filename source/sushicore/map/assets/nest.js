// nest.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const FILE_RADIUS = 34, SPACE = 16, RIM = 26, RIM_SHARE = 0.07;
const TICKS = 220, SETTLE_TICKS = 60, SPRING = 0.09, GRAVITY_X = 0.018, GRAVITY_Y = 0.03;
const GOLDEN_ANGLE = 2.39996;

/** A circle for every drawn node: the children of one lie inside its circle. */
class Nest {
  /** Places every node of an outline; `edges` are pairs of tree nodes, which draw siblings close. */
  constructor(outline, edges) {
    this.outline = outline;
    const size = outline.tree.size;
    this.x = new Float64Array(size);
    this.y = new Float64Array(size);
    this.r = new Float64Array(size);
    this.ax = new Float64Array(size);
    this.ay = new Float64Array(size);
    const links = this.siblingLinks(edges);
    for (let i = outline.nodes.length - 1; i >= 0; i--) {
      const node = outline.nodes[i];
      this.pack(node, outline.children.get(node), links.get(node) || []);
    }
    this.place(new Map());
  }

  /** Returns for each node the pairs of its children that an edge joins somewhere below them. */
  siblingLinks(edges) {
    const {parent, depth, stands} = this.outline, size = this.outline.tree.size;
    const links = new Map(), seen = new Set();
    for (const [from, to] of edges) {
      let a = stands[from], b = stands[to];
      if (a < 0 || b < 0) continue;
      while (depth.get(a) > depth.get(b)) a = parent.get(a);
      while (depth.get(b) > depth.get(a)) b = parent.get(b);
      if (a === b) continue;
      while (parent.get(a) !== parent.get(b)) {
        a = parent.get(a);
        b = parent.get(b);
      }
      const key = a * size + b;
      if (seen.has(key)) continue;
      seen.add(key);
      const holder = parent.get(a);
      if (!links.has(holder)) links.set(holder, []);
      links.get(holder).push([a, b]);
    }
    return links;
  }

  /** Places the children of one node around its middle and gives it the circle that holds them. */
  pack(node, children, links) {
    if (!children.length) {
      this.r[node] = FILE_RADIUS;
      return;
    }
    const degree = new Map();
    for (const pair of links) for (const end of pair) degree.set(end, (degree.get(end) || 0) + 1);
    const order = children.slice().sort((a, b) =>
      (degree.get(b) || 0) - (degree.get(a) || 0) || this.r[b] - this.r[a] || a - b);
    this.seed(order);
    for (let tick = 0; tick < TICKS; tick++) {
      this.draw(links, order, 1 - tick / TICKS);
      this.separate(order);
    }
    for (let tick = 0; tick < SETTLE_TICKS; tick++) this.separate(order);
    this.enclose(node, order);
  }

  /** Puts the children on a spiral, the first of the order in the middle. */
  seed(order) {
    let area = 0;
    order.forEach((child, i) => {
      area += (this.r[child] + SPACE / 2) ** 2;
      const reach = i ? Math.sqrt(area) : 0;
      this.x[child] = Math.cos(i * GOLDEN_ANGLE) * reach;
      this.y[child] = Math.sin(i * GOLDEN_ANGLE) * reach;
    });
  }

  /** Draws joined siblings toward each other and every sibling toward the middle. */
  draw(links, order, alpha) {
    for (const [a, b] of links) {
      const dx = this.x[b] - this.x[a], dy = this.y[b] - this.y[a], gap = Math.hypot(dx, dy) || 1;
      const goal = this.r[a] + this.r[b] + SPACE;
      if (gap <= goal) continue;
      const force = (gap - goal) / gap * SPRING * alpha, share = this.r[a] / (this.r[a] + this.r[b]);
      this.x[b] -= dx * force * share;
      this.y[b] -= dy * force * share;
      this.x[a] += dx * force * (1 - share);
      this.y[a] += dy * force * (1 - share);
    }
    for (const child of order) {
      this.x[child] -= this.x[child] * GRAVITY_X * alpha;
      this.y[child] -= this.y[child] * GRAVITY_Y * alpha;
    }
  }

  /** Pushes overlapping siblings apart, the smaller one moving further. */
  separate(order) {
    const sorted = order.slice().sort((a, b) => this.x[a] - this.x[b] || a - b);
    const widest = order.reduce((most, child) => Math.max(most, this.r[child]), 0);
    for (let i = 0; i < sorted.length; i++) {
      const a = sorted[i];
      for (let j = i + 1; j < sorted.length; j++) {
        const b = sorted[j];
        if (this.x[b] - this.x[a] > this.r[a] + widest + SPACE) break;
        const need = this.r[a] + this.r[b] + SPACE;
        let dx = this.x[b] - this.x[a], dy = this.y[b] - this.y[a], gap = Math.hypot(dx, dy);
        if (gap >= need) continue;
        if (gap < 0.01) {
          dx = Math.cos(b);
          dy = Math.sin(b);
          gap = 1;
        }
        const move = (need - gap) / gap * 0.8, share = this.r[a] / (this.r[a] + this.r[b]);
        this.x[b] += dx * move * share;
        this.y[b] += dy * move * share;
        this.x[a] -= dx * move * (1 - share);
        this.y[a] -= dy * move * (1 - share);
      }
    }
  }

  /** Moves the children around the middle of their box and sets the radius that holds them all. */
  enclose(node, order) {
    let left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity;
    for (const child of order) {
      left = Math.min(left, this.x[child] - this.r[child]);
      right = Math.max(right, this.x[child] + this.r[child]);
      top = Math.min(top, this.y[child] - this.r[child]);
      bottom = Math.max(bottom, this.y[child] + this.r[child]);
    }
    let reach = 0;
    for (const child of order) {
      this.x[child] -= (left + right) / 2;
      this.y[child] -= (top + bottom) / 2;
      reach = Math.max(reach, Math.hypot(this.x[child], this.y[child]) + this.r[child]);
    }
    this.r[node] = reach + Math.max(RIM, reach * RIM_SHARE);
  }

  /** Sets every node's absolute position; `offsets` says how far a node was dragged in its parent. */
  place(offsets) {
    const parent = this.outline.parent;
    for (const node of this.outline.nodes) {
      const up = parent.get(node), [dx, dy] = offsets.get(node) || [0, 0];
      this.ax[node] = (up < 0 ? 0 : this.ax[up] + this.x[node]) + dx;
      this.ay[node] = (up < 0 ? 0 : this.ay[up] + this.y[node]) + dy;
    }
  }

  /** Returns the box around the top nodes as left, top, right and bottom. */
  bounds() {
    const top = this.outline.children.get(0);
    if (!top.length) return [-1, -1, 1, 1];
    const box = [Infinity, Infinity, -Infinity, -Infinity];
    for (const node of top) {
      box[0] = Math.min(box[0], this.ax[node] - this.r[node]);
      box[1] = Math.min(box[1], this.ay[node] - this.r[node]);
      box[2] = Math.max(box[2], this.ax[node] + this.r[node]);
      box[3] = Math.max(box[3], this.ay[node] + this.r[node]);
    }
    return box;
  }
}
