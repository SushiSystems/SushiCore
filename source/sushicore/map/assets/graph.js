// graph.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Above this many ends every edge is drawn: the reduction needs memory quadratic in them. */
const REDUCTION_LIMIT = 1500;

/** The edges at one scale: each runs between the deepest closed nodes that hold its ends. */
class VisibleGraph {
  /** Folds the includes and links of the page's data; `open` says whether a node is open. */
  constructor(outline, data, open) {
    this.outline = outline;
    this.open = open;
    this.reps = new Map([[0, 0]]);
    this.edges = [];
    this.users = new Map();
    const tree = outline.tree, found = new Map();
    const add = (from, to, includes) => {
      const a = this.representative(outline.stands[from]), b = this.representative(outline.stands[to]);
      if (a < 0 || b < 0 || tree.inside(a, b) || tree.inside(b, a)) return;
      const key = a * tree.size + b;
      let edge = found.get(key);
      if (!edge) {
        edge = {source: a, target: b, includes: 0, implied: false};
        found.set(key, edge);
        this.edges.push(edge);
        this.users.set(b, (this.users.get(b) || 0) + 1);
      }
      edge.includes += includes;
    };
    for (const [from, to] of data.includes) add(from, to, 1);
    for (const [from, to] of data.links) add(from, to, 0);
    this.reduce();
  }

  /** Returns the drawn node an edge ending at `node` is drawn to: itself, or its closed ancestor. */
  representative(node) {
    if (node < 0) return -1;
    let found = this.reps.get(node);
    if (found === undefined) {
      const up = this.outline.parent.get(node), above = this.representative(up);
      found = above === up && this.open(up) ? node : above;
      this.reps.set(node, found);
    }
    return found;
  }

  /** Marks the edges a longer path already shows. */
  reduce() {
    const index = new Map();
    const at = node => {
      let found = index.get(node);
      if (found === undefined) {
        found = index.size;
        index.set(node, found);
      }
      return found;
    };
    const numbered = this.edges.map(edge => ({source: at(edge.source), target: at(edge.target), member: false}));
    if (index.size > REDUCTION_LIMIT) return;
    markImplied(index.size, numbered);
    numbered.forEach((edge, i) => { this.edges[i].implied = Boolean(edge.implied); });
  }
}
