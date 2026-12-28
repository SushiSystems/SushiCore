// lettering.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Returns a text cut with an ellipsis to fit a width in the context's font. */
function clipped(context, text, width) {
  if (context.measureText(text).width <= width) return text;
  let low = 0, high = text.length;
  while (low < high) {
    const middle = (low + high + 1) >> 1;
    if (context.measureText(text.slice(0, middle) + "\u2026").width <= width) low = middle;
    else high = middle - 1;
  }
  return low ? text.slice(0, low) + "\u2026" : "";
}

/** Returns a name on at most `most` lines, broken after an underscore, a dash, a dot or a slash. */
function wrapped(context, text, width, most) {
  if (most < 2 || context.measureText(text).width <= width) return [clipped(context, text, width)];
  const parts = text.split(/(?<=[_\-./])/);
  let first = "", at = 0;
  while (at < parts.length - 1 && context.measureText(first + parts[at]).width <= width) first += parts[at++];
  if (!first) return [clipped(context, text, width)];
  return [first, clipped(context, parts.slice(at).join(""), width)];
}
