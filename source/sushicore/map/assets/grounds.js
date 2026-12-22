// grounds.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Draws the faint circle of every open node of a frame, the outer ones first. */
function drawGrounds(context, frame) {
  const {scene, drawn} = frame;
  for (const item of drawn) {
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
