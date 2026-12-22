// arrangement.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** How far a person has dragged nodes inside their folders, kept between visits. */
class Arrangement {
  /** Reads the saved offsets from the storage `open` returns; a browser may refuse one. */
  constructor(tree, open) {
    this.tree = tree;
    this.open = open;
    this.key = "sushi-map:" + tree.repository;
    this.moved = {};
    try {
      this.moved = JSON.parse(open().getItem(this.key) || "{}");
    } catch (error) {
      console.warn(error);
    }
  }

  /** Returns the offset of each tree node that was dragged. */
  offsets() {
    const found = new Map();
    for (const [path, offset] of Object.entries(this.moved)) {
      const node = this.tree.byPath.get(path);
      if (node !== undefined) found.set(node, offset);
    }
    return found;
  }

  /** Adds a drag to a node's offset. */
  move(node, dx, dy) {
    const path = this.tree.path[node], [x, y] = this.moved[path] || [0, 0];
    this.moved[path] = [x + dx, y + dy];
  }

  /** Forgets every offset. */
  clear() {
    this.moved = {};
    this.save();
  }

  /** Writes the offsets to the storage. */
  save() {
    try {
      this.open().setItem(this.key, JSON.stringify(this.moved));
    } catch (error) {
      console.warn(error);
    }
  }
}
