// trail.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Returns the way from the repository down to a node as links, the node itself last. */
function trailOf(tree, outline, node) {
  const steps = [];
  for (let at = node; at >= 0; at = tree.parent[at]) {
    if (at === node || at === 0 || outline.stands[at] === at) steps.unshift(at);
  }
  return steps.map((at, i) => i === steps.length - 1
    ? `<b>${escapeHtml(tree.label(at))}</b>`
    : `<button data-node="${at}">${escapeHtml(tree.label(at))}</button>`).join(`<span>/</span>`);
}
