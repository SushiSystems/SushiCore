// renderer.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Draws one frame of a nest: it lists what is on screen and lays the circles, edges and names. */
class Renderer {
  /** Keeps the canvas and the camera the picture is seen through. */
  constructor(canvas, camera) {
    this.canvas = canvas;
    this.camera = camera;
    this.context = canvas.getContext("2d");
    this.drawn = [];
  }

  /**
   * Draws the `scene`: its outline, nest, levels, graph, the active and selected nodes, and what is
   * unplugged, broken and switched on.
   */
  draw(scene) {
    const context = this.context, ratio = window.devicePixelRatio || 1;
    const width = this.canvas.clientWidth, height = this.canvas.clientHeight;
    if (this.canvas.width !== Math.round(width * ratio) || this.canvas.height !== Math.round(height * ratio)) {
      this.canvas.width = Math.round(width * ratio);
      this.canvas.height = Math.round(height * ratio);
    }
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.clearRect(0, 0, width, height);
    this.drawn = [];
    this.collect(scene, 0, 1, width, height);
    const near = this.neighbours(scene);
    const frame = {scene, camera: this.camera, drawn: this.drawn, near, width, height};
    for (const layer of [drawGrounds, drawEdges, drawDots, drawLabels]) layer(context, frame);
  }

  /** Lists what is on screen below a node, each with how far it has faded in and opened. */
  collect(scene, node, alpha, width, height) {
    const {outline, nest, levels} = scene, camera = this.camera;
    const [x, y] = camera.toScreen(nest.ax[node], nest.ay[node]);
    const reach = nest.r[node] * camera.scale;
    if (node !== 0 && (x + reach < 0 || y + reach < 0 || x - reach > width || y - reach > height)) return;
    const children = outline.children.get(node);
    const open = children.length ? levels.openness(node, camera.scale) : 0;
    if (node !== 0) this.drawn.push({node, x, y, reach, alpha, open, holds: children.length > 0});
    if (open <= 0) return;
    for (const child of children) this.collect(scene, child, alpha * open, width, height);
  }

  /** Returns the nodes an edge away from the active one, or null when nothing is active. */
  neighbours(scene) {
    const {graph, active, outline} = scene, tree = outline.tree;
    if (active < 0) return null;
    const near = new Set([active]);
    for (const edge of graph.edges) {
      const a = tree.inside(edge.source, active), b = tree.inside(edge.target, active);
      if (a === b) continue;
      near.add(a ? edge.target : edge.source);
    }
    return near;
  }
}
