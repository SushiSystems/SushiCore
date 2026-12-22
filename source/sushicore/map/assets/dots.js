// dots.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Returns the radius a closed node's dot has on screen at a zoom `scale`. */
function dotRadius(scene, item, scale) {
  if (item.holds) {
    const files = scene.outline.tree.files[item.node];
    return Math.max(3, Math.min(item.reach * 0.45, 30, 4 + 0.9 * Math.sqrt(files)));
  }
  const users = scene.graph.users.get(item.node) || 0;
  const wanted = (3 + 1.3 * Math.sqrt(users)) * Math.min(1.7, scale + 0.4);
  return Math.max(1.5, Math.min(item.reach * 0.5, wanted));
}

/** Draws the dot of every node of a frame that is not fully open, fading it out as the node opens. */
function drawDots(context, frame) {
  const {scene, camera, drawn, near} = frame, tree = scene.outline.tree;
  for (const item of drawn) {
    if (item.open >= 1) continue;
    const radius = dotRadius(scene, item, camera.scale), unplugged = scene.unplugged.has(item.node);
    const dim = (near && !near.has(item.node)) || unplugged ? 0.2 : 1;
    context.globalAlpha = item.alpha * Math.max(0, 1 - 1.6 * item.open) * dim;
    context.fillStyle = dotColour(tree, scene.active, item.node);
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
function dotColour(tree, active, node) {
  if (node === active) return INK.focus;
  if (tree.isTest(node)) return INK.test;
  if (tree.name[node].endsWith(".md")) return INK.page;
  return tree.kind[node] === MODULE ? INK.module : INK.node;
}
