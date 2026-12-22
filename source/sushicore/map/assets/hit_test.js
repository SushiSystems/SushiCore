// hit_test.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/**
 * Returns the node under a screen point among what a frame `drawn` at a zoom `scale`: a dot, else
 * the smallest open circle, else -1.
 */
function nodeAt(scene, drawn, scale, x, y) {
  let dot = -1, best = Infinity, ground = -1, smallest = Infinity;
  for (const item of drawn) {
    if (item.alpha < 0.5) continue;
    const gap = Math.hypot(item.x - x, item.y - y);
    if (item.open < 0.5) {
      if (gap <= Math.max(dotRadius(scene, item, scale) + 5, 9) && gap < best) {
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
