// renderer.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const INK = {
  node: "#b4b4b4", module: "#d8d8d8", test: "#6e6e6e", page: "#7fb48f", focus: "#a78bfa",
  text: "#dadada", muted: "#8c8c8c", out: "#338ced", in: "#e76624", broken: "#eb6263",
  rim: "rgba(255,255,255,0.09)", ground: "rgba(255,255,255,0.014)", heading: "rgba(255,255,255,0.42)",
};
const LABEL_FONT = '12px system-ui, "Segoe UI", sans-serif';
const HEADING_FONT = '600 13px system-ui, "Segoe UI", sans-serif';
/** How strong an edge is at rest, fading as their number grows so they never bury the nodes. */
const EDGE_STRONG = 0.16, EDGE_FAINT = 0.014, EDGES_AT_STRONG = 160;
/** A file is named once its circle is this large on screen. */
const NAMED_REACH = 15;
/** The height under the search box, below which a heading of a node larger than the window stays. */
const HEADING_TOP = 68;

/** Draws one frame of a nest: the circles of the open nodes, edges, dots and the names with room. */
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
    this.drawGrounds(scene);
    this.drawEdges(scene);
    this.drawDots(scene, near);
    const taken = new Map();
    this.drawHeadings(scene, taken, width, height);
    this.drawLabels(scene, near, taken, width, height);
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

  /** Returns the radius a closed node's dot has on screen. */
  radius(scene, item) {
    if (item.holds) {
      const files = scene.outline.tree.files[item.node];
      return Math.max(3, Math.min(item.reach * 0.45, 30, 4 + 0.9 * Math.sqrt(files)));
    }
    const users = scene.graph.users.get(item.node) || 0;
    const wanted = (3 + 1.3 * Math.sqrt(users)) * Math.min(1.7, this.camera.scale + 0.4);
    return Math.max(1.5, Math.min(item.reach * 0.5, wanted));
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

  /** Draws the faint circle of every open node, the outer ones first. */
  drawGrounds(scene) {
    const context = this.context;
    for (const item of this.drawn) {
      if (item.open <= 0) continue;
      context.globalAlpha = item.alpha * item.open;
      context.beginPath();
      context.arc(item.x, item.y, item.reach, 0, 2 * Math.PI);
      context.fillStyle = INK.ground;
      context.fill();
      const ring = scene.broken.has(item.node) ? INK.broken : item.node === scene.selected ? INK.focus : "";
      context.strokeStyle = ring || INK.rim;
      context.lineWidth = ring ? 2 : 1;
      const dashed = scene.unplugged.has(item.node) || scene.outline.tree.isTest(item.node);
      context.setLineDash(dashed ? [4, 4] : []);
      context.stroke();
      context.setLineDash([]);
    }
    context.globalAlpha = 1;
  }

  /** Returns where an edge meets a node on screen, and how far from there its line stops. */
  end(scene, node) {
    const {nest, levels, outline} = scene;
    const [x, y] = this.camera.toScreen(nest.ax[node], nest.ay[node]);
    const holds = outline.children.get(node).length > 0;
    const open = holds && levels.isOpen(node, this.camera.scale);
    const reach = nest.r[node] * this.camera.scale;
    return {x, y, open, radius: open ? reach : this.radius(scene, {node, reach, holds})};
  }

  /** Draws the edges: faint at rest, blue for what the active node uses and orange for its users. */
  drawEdges(scene) {
    const context = this.context, {graph, active, outline} = scene, tree = outline.tree;
    const strength = EDGE_STRONG * EDGES_AT_STRONG / Math.max(1, graph.edges.length);
    const rest = `rgba(255,255,255,${Math.max(EDGE_FAINT, Math.min(EDGE_STRONG, strength))})`;
    const ends = new Map();
    const of = node => {
      let found = ends.get(node);
      if (!found) {
        found = this.end(scene, node);
        ends.set(node, found);
      }
      return found;
    };
    const width = this.canvas.clientWidth, height = this.canvas.clientHeight;
    const seen = end => end.x >= 0 && end.y >= 0 && end.x <= width && end.y <= height;
    for (const edge of graph.edges) {
      const out = active >= 0 && tree.inside(edge.source, active);
      const into = active >= 0 && tree.inside(edge.target, active);
      const touches = out !== into;
      if (!touches && edge.implied && !scene.allLinks) continue;
      const a = of(edge.source), b = of(edge.target);
      const dx = b.x - a.x, dy = b.y - a.y, gap = Math.hypot(dx, dy);
      const skipA = a.open ? a.radius : 0, skipB = b.open ? b.radius : 0;
      if (gap <= skipA + skipB) continue;
      const ux = dx / gap, uy = dy / gap;
      context.globalAlpha = (active >= 0 && !touches) || (!touches && !seen(a) && !seen(b)) ? 0.3 : 1;
      context.strokeStyle = context.fillStyle = touches ? (out ? INK.out : INK.in) : rest;
      context.lineWidth = touches ? 1.5 : 1;
      context.setLineDash(edge.includes ? [] : [4, 4]);
      context.beginPath();
      context.moveTo(a.x + ux * skipA, a.y + uy * skipA);
      context.lineTo(b.x - ux * skipB, b.y - uy * skipB);
      context.stroke();
      if (scene.arrows || touches) this.drawHead(b.x, b.y, Math.atan2(dy, dx), b.radius);
    }
    context.globalAlpha = 1;
    context.setLineDash([]);
  }

  /** Draws an arrow head where a line meets the circle it points at. */
  drawHead(x, y, angle, radius) {
    const context = this.context;
    const tipX = x - Math.cos(angle) * (radius + 2), tipY = y - Math.sin(angle) * (radius + 2);
    context.beginPath();
    context.moveTo(tipX, tipY);
    context.lineTo(tipX - 7 * Math.cos(angle - 0.4), tipY - 7 * Math.sin(angle - 0.4));
    context.lineTo(tipX - 7 * Math.cos(angle + 0.4), tipY - 7 * Math.sin(angle + 0.4));
    context.closePath();
    context.fill();
  }

  /** Draws the dot of every node that is not fully open, fading it out as the node opens. */
  drawDots(scene, near) {
    const context = this.context, tree = scene.outline.tree;
    for (const item of this.drawn) {
      if (item.open >= 1) continue;
      const radius = this.radius(scene, item), unplugged = scene.unplugged.has(item.node);
      const dim = (near && !near.has(item.node)) || unplugged ? 0.2 : 1;
      context.globalAlpha = item.alpha * Math.max(0, 1 - 1.6 * item.open) * dim;
      context.fillStyle = this.dotColour(tree, scene.active, item.node);
      context.beginPath();
      context.arc(item.x, item.y, radius, 0, 2 * Math.PI);
      context.fill();
      const ring = scene.broken.has(item.node) ? INK.broken
        : item.node === scene.selected ? INK.focus : unplugged ? INK.muted : "";
      if (!ring) continue;
      context.strokeStyle = ring;
      context.lineWidth = 2;
      context.setLineDash(unplugged ? [3, 3] : []);
      context.beginPath();
      context.arc(item.x, item.y, radius + 3.5, 0, 2 * Math.PI);
      context.stroke();
      context.setLineDash([]);
    }
    context.globalAlpha = 1;
  }

  /** Returns the colour of a dot: the active one, a test, a page, a module or anything else. */
  dotColour(tree, active, node) {
    if (node === active) return INK.focus;
    if (tree.isTest(node)) return INK.test;
    if (tree.name[node].endsWith(".md")) return INK.page;
    return tree.kind[node] === MODULE ? INK.module : INK.node;
  }

  /** Writes the name of each open node at the top of its circle, staying on screen while inside it. */
  drawHeadings(scene, taken, width, height) {
    const context = this.context, label = scene.outline.label;
    context.font = HEADING_FONT;
    context.textAlign = "center";
    context.textBaseline = "top";
    context.fillStyle = INK.heading;
    for (const item of this.drawn) {
      if (item.open <= 0) continue;
      const text = label.get(item.node);
      const x = Math.min(width - 60, Math.max(60, item.x));
      const top = Math.max(item.y - item.reach + 10, HEADING_TOP);
      const half = context.measureText(text).width / 2 + 6;
      if (top > height || top > item.y + item.reach - 30 || Math.abs(x - item.x) > item.reach) continue;
      if (!this.claim(taken, x - half, top, x + half, top + 17)) continue;
      context.globalAlpha = item.alpha * item.open;
      context.fillText(text, x, top);
    }
    context.globalAlpha = 1;
  }

  /** Writes the names of the closed nodes that fit, the active and largest first. */
  drawLabels(scene, near, taken, width, height) {
    const context = this.context, {outline, active} = scene, tree = outline.tree;
    const rank = item => (item.node === active ? 3e9 : 0) + (near && near.has(item.node) ? 2e9 : 0)
      + (item.holds ? 1e8 : 0) + item.reach;
    const closed = this.drawn.filter(one => one.open < 0.5);
    context.font = LABEL_FONT;
    context.textAlign = "center";
    context.textBaseline = "top";
    for (const item of closed.sort((a, b) => rank(b) - rank(a) || a.node - b.node)) {
      const wanted = near !== null && near.has(item.node);
      if (near !== null && !wanted) continue;
      if (!item.holds && !wanted && item.reach < NAMED_REACH) continue;
      if (item.x < -80 || item.y < -40 || item.x > width + 80 || item.y > height + 40) continue;
      const text = outline.label.get(item.node);
      const top = item.y + this.radius(scene, item) + 4, half = context.measureText(text).width / 2 + 4;
      if (!this.claim(taken, item.x - half, top, item.x + half, top + 15)) continue;
      context.globalAlpha = item.alpha * Math.max(0, 1 - 1.6 * item.open);
      context.fillStyle = item.node === active ? "#ffffff" : tree.isTest(item.node) ? INK.muted : INK.text;
      context.fillText(text, item.x, top);
    }
    context.globalAlpha = 1;
  }

  /** Returns whether a label's box is free, and keeps it when it is; boxes are filed by row. */
  claim(taken, left, top, right, bottom) {
    const first = Math.floor(top / 16), last = Math.floor(bottom / 16);
    for (let row = first; row <= last; row++) {
      for (const box of taken.get(row) || []) {
        if (left < box[2] && right > box[0] && top < box[3] && bottom > box[1]) return false;
      }
    }
    for (let row = first; row <= last; row++) {
      if (!taken.has(row)) taken.set(row, []);
      taken.get(row).push([left, top, right, bottom]);
    }
    return true;
  }

  /** Returns the tree node under a screen point in the last frame: a dot, else the smallest circle. */
  nodeAt(scene, x, y) {
    let dot = -1, best = Infinity, ground = -1, smallest = Infinity;
    for (const item of this.drawn) {
      if (item.alpha < 0.5) continue;
      const gap = Math.hypot(item.x - x, item.y - y);
      if (item.open < 0.5) {
        if (gap <= Math.max(this.radius(scene, item) + 5, 9) && gap < best) {
          best = gap;
          dot = item.node;
        }
      } else if (gap <= item.reach && item.reach < smallest) {
        smallest = item.reach;
        ground = item.node;
      }
    }
    return dot >= 0 ? dot : ground;
  }
}
