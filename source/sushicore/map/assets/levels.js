// levels.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** A node opens once its circle has this radius on screen. */
const OPEN_RADIUS = 110;
/** How much further than its parent's depth a depth needs the view zoomed, from the fitted view. */
const FIRST_STEP = 1.15, DEPTH_STEP = 1.45;
/** A node has faded in fully at this multiple of the scale it opens at. */
const FADE = 1.18;

/** The scale at which each drawn node opens, and how far it has opened at a scale. */
class Levels {
  /**
   * Reads the thresholds from an outline and its circles. `fit` is the scale that shows the whole
   * map; `mode` is "zoom", or "overview", "modules" or "files" to hold one depth at every scale.
   */
  constructor(outline, nest, fit, mode) {
    this.at = new Float64Array(outline.tree.size).fill(Infinity);
    const holds = mode === "modules" ? this.holdingModules(outline) : null;
    for (const node of outline.nodes) {
      if (!outline.children.get(node).length) continue;
      const up = outline.parent.get(node);
      if (up < 0) this.at[node] = 0;
      else if (mode === "files") this.at[node] = 0;
      else if (mode === "modules") this.at[node] = holds.has(node) ? 0 : Infinity;
      else if (mode === "zoom") {
        const deep = fit * FIRST_STEP * DEPTH_STEP ** (outline.depth.get(node) - 1);
        this.at[node] = Math.max(OPEN_RADIUS / nest.r[node], deep, this.at[up]);
      }
    }
    this.steps = outline.nodes.map(node => this.at[node] * (1 + (FADE - 1) / 2))
      .filter(Number.isFinite).sort((a, b) => a - b);
  }

  /** Returns the nodes with a module somewhere below them. */
  holdingModules(outline) {
    const found = new Set();
    for (const node of outline.nodes) {
      if (outline.tree.kind[node] !== MODULE) continue;
      for (let up = outline.parent.get(node); up >= 0; up = outline.parent.get(up)) found.add(up);
    }
    return found;
  }

  /** Returns how far a node has opened at a scale: 0 while closed, 1 once open. */
  openness(node, scale) {
    const at = this.at[node];
    if (at === 0) return 1;
    return Math.min(1, Math.max(0, (scale / at - 1) / (FADE - 1)));
  }

  /** Returns whether a node is more open than closed at a scale. */
  isOpen(node, scale) { return this.openness(node, scale) >= 0.5; }

  /** Returns a number that changes only when the set of open nodes does. */
  stage(scale) {
    let low = 0, high = this.steps.length;
    while (low < high) {
      const middle = (low + high) >> 1;
      if (this.steps[middle] <= scale) low = middle + 1;
      else high = middle;
    }
    return low;
  }

  /** Returns the scale at which a node is shown fully open. */
  openScale(node) { return this.at[node] * FADE; }
}
