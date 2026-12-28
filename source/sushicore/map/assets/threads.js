// threads.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Draws a line for each dependency a spotlighted finding names, from the user to what it uses. */
function drawThreads(context, scene, place) {
  context.setLineDash([]);
  for (const finding of scene.spotlight) {
    const nodes = finding.nodes.map(node => scene.outline.stands[node]).filter(node => node > 0);
    if (nodes.length < 2) continue;
    const colour = INK[scene.findings.severity(finding)];
    context.globalAlpha = 0.9;
    context.strokeStyle = context.fillStyle = colour;
    context.lineWidth = 1.6;
    const ends = nodes.length === 2 ? [nodes] : nodes.map((node, i) => [node, nodes[(i + 1) % nodes.length]]);
    for (const [from, to] of ends) drawThread(context, place(from), place(to));
  }
}

/** Draws one bent line between two boxes on screen, with an arrow head at the second. */
function drawThread(context, from, to) {
  const ax = from.x + from.w / 2, ay = from.y + from.h / 2, bx = to.x + to.w / 2, by = to.y + to.h / 2;
  const bend = Math.min(60, Math.hypot(bx - ax, by - ay) * 0.18);
  const length = Math.hypot(bx - ax, by - ay) || 1;
  const cx = (ax + bx) / 2 - (by - ay) / length * bend, cy = (ay + by) / 2 + (bx - ax) / length * bend;
  const [tipX, tipY] = borderPoint(to, cx, cy), [startX, startY] = borderPoint(from, cx, cy);
  context.beginPath();
  context.moveTo(startX, startY);
  context.quadraticCurveTo(cx, cy, tipX, tipY);
  context.stroke();
  const angle = Math.atan2(tipY - cy, tipX - cx);
  context.beginPath();
  context.moveTo(tipX, tipY);
  context.lineTo(tipX - 8 * Math.cos(angle - 0.4), tipY - 8 * Math.sin(angle - 0.4));
  context.lineTo(tipX - 8 * Math.cos(angle + 0.4), tipY - 8 * Math.sin(angle + 0.4));
  context.closePath();
  context.fill();
}

/** Returns where the line from the middle of a box toward a point leaves the box. */
function borderPoint({x, y, w, h}, toX, toY) {
  const mx = x + w / 2, my = y + h / 2, dx = toX - mx, dy = toY - my;
  const share = Math.min(1, w / 2 / (Math.abs(dx) || 1e-9), h / 2 / (Math.abs(dy) || 1e-9));
  return [mx + dx * share, my + dy * share];
}
