// focus_arrows.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** The share of a gap between two columns an arrow head may take, and its bounds in pixels. */
const HEAD_SHARE = 0.12, HEAD_LEAST = 6, HEAD_MOST = 16;
/** The room above and below the ends on the card, in pixels. */
const CARD_ROOM = 18;
/** The furthest two ends on the card lie apart, in pixels. */
const END_MOST = 34;

/** Returns how long an arrow head is in a gap of some width. */
function headLength(gap) { return Math.max(HEAD_LEAST, Math.min(HEAD_MOST, gap * HEAD_SHARE)); }

/** Returns the heights of the ends on a card, spread evenly and as level with the middle of the rows as the card allows. */
function endsOn(card, rows) {
  const room = Math.max(0, card.height - 2 * CARD_ROOM), step = Math.min(END_MOST, room / Math.max(1, rows.length));
  const span = step * (rows.length - 1), level = rows.reduce((sum, row) => sum + row.top + row.height / 2, 0) / rows.length;
  const highest = card.top + (card.height - room) / 2, lowest = highest + room - span;
  const first = Math.max(highest, Math.min(lowest, level - span / 2));
  return {step, heights: rows.map((_, i) => first + i * step)};
}

/**
 * Returns the arrows between a card and the rows beside it as SVG paths: a body, its width and a
 * head at the end that is depended on. Boxes are given by left, right, top and height, a row also
 * by its share of the strongest one, from 0 to 1. Every measure follows the room there is.
 */
function focusArrows(card, rows, incoming) {
  const {step, heights} = endsOn(card, rows);
  return rows.map((row, i) => {
    const gap = Math.max(0, incoming ? card.left - row.right : row.left - card.right);
    const beside = [incoming ? row.right : row.left, row.top + row.height / 2];
    const inner = [incoming ? card.left : card.right, heights[i]];
    const [from, to] = incoming ? [beside, inner] : [inner, beside];
    const length = headLength(gap), room = Math.min(row.height, step || row.height);
    const width = Math.max(1, Math.min(room * 0.5, gap * 0.08, 10) * Math.sqrt(row.share));
    const half = Math.max(2.5, Math.min(length * 0.6 + width / 2, room * 0.5));
    const neck = to[0] - length, middle = (from[0] + neck) / 2;
    return {
      width,
      body: `M${from[0]},${from[1]}C${middle},${from[1]} ${middle},${to[1]} ${neck + 1},${to[1]}`,
      head: `M${to[0]},${to[1]}L${neck},${to[1] - half}L${neck},${to[1] + half}Z`,
    };
  });
}
