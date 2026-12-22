// edges.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** How strong an edge is at rest, fading as their number grows so they never bury the nodes. */
const EDGE_STRONG = 0.16, EDGE_FAINT = 0.014, EDGES_AT_STRONG = 160;

/** Draws the edges of a frame: faint at rest, blue for what the active node uses, orange for its users. */
function drawEdges(context, frame) {
  const {scene, camera, width, height} = frame, {graph, active, outline} = scene, tree = outline.tree;
  const strength = EDGE_STRONG * EDGES_AT_STRONG / Math.max(1, graph.edges.length);
  const rest = `rgba(255,255,255,${Math.max(EDGE_FAINT, Math.min(EDGE_STRONG, strength))})`;
  const ends = new Map();
  const of = node => {
    let found = ends.get(node);
    if (!found) {
      found = edgeEnd(scene, camera, node);
      ends.set(node, found);
    }
    return found;
  };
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
    if (scene.arrows || touches) drawHead(context, b.x, b.y, Math.atan2(dy, dx), b.radius);
  }
  context.globalAlpha = 1;
  context.setLineDash([]);
}

/** Returns where an edge meets a node on screen, and how far from there its line stops. */
function edgeEnd(scene, camera, node) {
  const {nest, levels, outline} = scene;
  const [x, y] = camera.toScreen(nest.ax[node], nest.ay[node]);
  const holds = outline.children.get(node).length > 0;
  const open = holds && levels.isOpen(node, camera.scale);
  const reach = nest.r[node] * camera.scale;
  return {x, y, open, radius: open ? reach : dotRadius(scene, {node, reach, holds}, camera.scale)};
}

/** Draws an arrow head where a line meets the circle it points at. */
function drawHead(context, x, y, angle, radius) {
  const tipX = x - Math.cos(angle) * (radius + 2), tipY = y - Math.sin(angle) * (radius + 2);
  context.beginPath();
  context.moveTo(tipX, tipY);
  context.lineTo(tipX - 7 * Math.cos(angle - 0.4), tipY - 7 * Math.sin(angle - 0.4));
  context.lineTo(tipX - 7 * Math.cos(angle + 0.4), tipY - 7 * Math.sin(angle + 0.4));
  context.closePath();
  context.fill();
}
