// relations.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** What one node depends on and what uses it, counted at every depth of the tree. */
class Relations {
  /** Counts the edges of the page's data that cross the border of a tree node. */
  constructor(tree, data, node) {
    this.tree = tree;
    this.node = node;
    this.out = new Map();
    this.in = new Map();
    this.lines = new Map();
    for (const [from, to, line] of data.includes) this.note(from, to, 1, `${tree.path[from]}:${line}`);
    for (const [from, to, where] of data.links) this.note(from, to, 0, where);
  }

  /** Counts one edge when exactly one of its ends lies in the node. */
  note(from, to, includes, where) {
    const leaves = this.tree.inside(from, this.node), enters = this.tree.inside(to, this.node);
    if (leaves === enters) return;
    const side = leaves ? this.out : this.in, far = leaves ? to : from;
    for (let at = far; at > 0 && !this.tree.inside(this.node, at); at = this.tree.parent[at]) {
      side.set(at, (side.get(at) || 0) + includes);
      const key = (leaves ? 1 : -1) * at;
      if (!this.lines.has(key)) this.lines.set(key, where);
    }
  }

  /**
   * Returns the far ends of one side as rows of node, count and first line, the strongest first:
   * whole modules for a folder or a module, single files for a file. The tests come last.
   */
  ends(outgoing) {
    const tree = this.tree, side = outgoing ? this.out : this.in, rows = [];
    for (const [node, count] of side) {
      const wanted = tree.kind[this.node] === FILE ? tree.kind[node] === FILE
        : tree.kind[node] === MODULE || (tree.kind[node] === FILE && tree.owner[node] < 0);
      if (wanted) rows.push({node, count, where: this.lines.get(outgoing ? node : -node)});
    }
    return rows.sort((a, b) => tree.isTest(a.node) - tree.isTest(b.node) || b.count - a.count || tree.path[a.node].localeCompare(tree.path[b.node]));
  }
}

/** The dependencies between whole modules; a test rests on a module without adding to its weight. */
class ModuleGraph {
  /** Folds the edges of the page's data. */
  constructor(tree, data) {
    this.tree = tree;
    this.counts = new Map();
    this.users = new Map();
    const add = (from, to, includes) => {
      const a = tree.owner[from], b = tree.owner[to];
      if (a < 0 || b < 0 || a === b) return;
      const key = a * tree.size + b, known = this.counts.get(key);
      if (known === undefined && !tree.isTest(a)) this.users.set(b, (this.users.get(b) || 0) + 1);
      this.counts.set(key, (known || 0) + includes);
    };
    for (const [from, to] of data.includes) add(from, to, 1);
    for (const [from, to] of data.links) add(from, to, 0);
    this.most = Math.max(1, ...this.users.values());
  }

  /** Returns how many includes lead from one module to another, or undefined for no dependency. */
  between(from, to) { return this.counts.get(from * this.tree.size + to); }

  /** Returns how much of the repository rests on a module, from 0 to 1. */
  weight(node) { return Math.log1p(this.users.get(node) || 0) / Math.log1p(this.most); }
}
