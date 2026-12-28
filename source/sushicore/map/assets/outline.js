// outline.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/**
 * The tree as it is drawn: a folder that holds one folder is joined to it under the outer name.
 * Its nodes are numbers of the tree.
 */
class Outline {
  /** Builds the drawn tree of a tree. */
  constructor(tree) {
    this.tree = tree;
    this.nodes = [];
    this.children = new Map();
    this.parent = new Map();
    this.label = new Map();
    this.depth = new Map();
    this.stands = new Int32Array(tree.size).fill(-1);
    this.add(0, -1, 0);
  }

  /** Adds the drawn node standing for a tree node and everything below it, and returns it. */
  add(node, parent, depth) {
    const tree = this.tree, held = [node];
    let at = node, label = tree.label(node);
    let below = tree.children[node];
    while (node !== 0 && below.length === 1 && tree.kind[below[0]] !== FILE) {
      const child = below[0];
      if (tree.kind[at] === MODULE && tree.kind[child] === MODULE) break;
      held.push(child);
      if (tree.kind[at] !== MODULE) {
        at = child;
        if (tree.kind[child] === MODULE) label += "/" + tree.label(child);
      }
      below = tree.children[child];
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
