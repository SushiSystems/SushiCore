// outline.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/**
 * The tree as it is drawn: without the tests unless they are asked for, and with a folder that
 * holds one folder joined to it under the outer name. Its nodes are numbers of the tree.
 */
class Outline {
  /** Builds the drawn tree of a tree; `tests` says whether test modules are in it. */
  constructor(tree, tests) {
    this.tree = tree;
    this.tests = tests;
    this.nodes = [];
    this.children = new Map();
    this.parent = new Map();
    this.label = new Map();
    this.depth = new Map();
    this.stands = new Int32Array(tree.size).fill(-1);
    this.shown = new Int8Array(tree.size).fill(-1);
    this.add(0, -1, 0);
  }

  /** Returns whether a tree node has anything to draw. */
  visible(node) {
    if (this.tests) return true;
    if (this.shown[node] < 0) {
      const tree = this.tree;
      this.shown[node] = !tree.isTest(node)
        && (tree.kind[node] === FILE || node === 0 || tree.children[node].some(child => this.visible(child))) ? 1 : 0;
    }
    return this.shown[node] === 1;
  }

  /** Adds the drawn node standing for a tree node and everything below it, and returns it. */
  add(node, parent, depth) {
    const tree = this.tree, held = [node];
    let at = node, label = tree.label(node);
    let below = tree.children[node].filter(child => this.visible(child));
    while (node !== 0 && below.length === 1 && tree.kind[below[0]] !== FILE) {
      const child = below[0];
      if (tree.kind[at] === MODULE && tree.kind[child] === MODULE) break;
      held.push(child);
      if (tree.kind[at] !== MODULE) {
        at = child;
        if (tree.kind[child] === MODULE) label += "/" + tree.label(child);
      }
      below = tree.children[child].filter(next => this.visible(next));
    }
    for (const one of held) this.stands[one] = at;
    this.nodes.push(at);
    this.parent.set(at, parent);
    this.label.set(at, label);
    this.depth.set(at, depth);
    this.children.set(at, []);
    for (const child of below) this.children.get(at).push(this.add(child, at, depth + 1));
    return at;
  }
}
