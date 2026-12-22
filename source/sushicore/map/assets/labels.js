// labels.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const LABEL_FONT = '12px system-ui, "Segoe UI", sans-serif';
const HEADING_FONT = '600 13px system-ui, "Segoe UI", sans-serif';
/** A file is named once its circle is this large on screen. */
const NAMED_REACH = 15;
/** The height under the search box, below which a heading of a node larger than the window stays. */
const HEADING_TOP = 68;

/** Writes the names of a frame where there is room: the headings first, then the closed nodes. */
function drawLabels(context, frame) {
  const taken = new Map();
  drawHeadings(context, frame, taken);
  drawNames(context, frame, taken);
}

/** Writes the name of each open node at the top of its circle, staying on screen while inside it. */
function drawHeadings(context, frame, taken) {
  const {scene, drawn, width, height} = frame, label = scene.outline.label;
  context.font = HEADING_FONT;
  context.textAlign = "center";
  context.textBaseline = "top";
  context.fillStyle = INK.heading;
  for (const item of drawn) {
    if (item.open <= 0) continue;
    const text = label.get(item.node);
    const x = Math.min(width - 60, Math.max(60, item.x));
    const top = Math.max(item.y - item.reach + 10, HEADING_TOP);
    const half = context.measureText(text).width / 2 + 6;
    if (top > height || top > item.y + item.reach - 30 || Math.abs(x - item.x) > item.reach) continue;
    if (!claimBox(taken, x - half, top, x + half, top + 17)) continue;
    context.globalAlpha = item.alpha * item.open;
    context.fillText(text, x, top);
  }
  context.globalAlpha = 1;
}

/** Writes the names of the closed nodes that fit, the active and largest first. */
function drawNames(context, frame, taken) {
  const {scene, camera, drawn, near, width, height} = frame, {outline, active} = scene, tree = outline.tree;
  const rank = item => (item.node === active ? 3e9 : 0) + (near && near.has(item.node) ? 2e9 : 0)
    + (item.holds ? 1e8 : 0) + item.reach;
  const closed = drawn.filter(one => one.open < 0.5);
  context.font = LABEL_FONT;
  context.textAlign = "center";
  context.textBaseline = "top";
  for (const item of closed.sort((a, b) => rank(b) - rank(a) || a.node - b.node)) {
    const wanted = near !== null && near.has(item.node);
    if (near !== null && !wanted) continue;
    if (!item.holds && !wanted && item.reach < NAMED_REACH) continue;
    if (item.x < -80 || item.y < -40 || item.x > width + 80 || item.y > height + 40) continue;
    const text = outline.label.get(item.node);
    const top = item.y + dotRadius(scene, item, camera.scale) + 4, half = context.measureText(text).width / 2 + 4;
    if (!claimBox(taken, item.x - half, top, item.x + half, top + 15)) continue;
    context.globalAlpha = item.alpha * Math.max(0, 1 - 1.6 * item.open);
    context.fillStyle = item.node === active ? "#ffffff" : tree.isTest(item.node) ? INK.muted : INK.text;
    context.fillText(text, item.x, top);
  }
  context.globalAlpha = 1;
}

/** Returns whether a label's box is free, and keeps it when it is; boxes are filed by row. */
function claimBox(taken, left, top, right, bottom) {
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
