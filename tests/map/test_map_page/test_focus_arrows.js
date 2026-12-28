// test_focus_arrows.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const test = require("node:test");
const assert = require("node:assert/strict");
const {load} = require("./page_scripts.js");

const {focusArrows, headLength} = load(["focus_arrows.js"], ["focusArrows", "headLength"]);

/** Returns a card with a column of rows on one side, in a page of some width. */
function page(width, incoming, count = 4) {
  const card = {left: width * 0.4, right: width * 0.6, top: 20, height: 300};
  const rows = Array.from({length: count}, (_, i) => ({
    left: incoming ? 0 : width * 0.7, right: incoming ? width * 0.3 : width, top: 20 + i * 40, height: 32,
    share: 1 / (i + 1)}));
  return {card, rows, arrows: focusArrows(card, rows, incoming)};
}

/** Returns the numbers of a path. */
function numbers(path) { return path.match(/-?[\d.]+/g).map(Number); }

for (const width of [400, 1200, 3000]) {
  test(`at ${width} pixels an arrow leaves its row and its head touches the card`, () => {
    const {card, rows, arrows} = page(width, true);
    arrows.forEach(({body, head}, i) => {
      assert.deepEqual(numbers(body).slice(0, 2), [rows[i].right, rows[i].top + 16]);
      assert.equal(numbers(head)[0], card.left);
    });
  });

  test(`at ${width} pixels an arrow leaves the card and its head touches the row`, () => {
    const {card, rows, arrows} = page(width, false);
    arrows.forEach(({body, head}, i) => {
      assert.equal(numbers(body)[0], card.right);
      assert.deepEqual(numbers(head).slice(0, 2), [rows[i].left, rows[i].top + 16]);
    });
  });
}

test("a head grows with the gap between its bounds", () => {
  assert.deepEqual([headLength(10), headLength(100), headLength(1000)], [6, 12, 16]);
});

test("the stronger dependency has the wider arrow", () => {
  const widths = page(1200, true).arrows.map(arrow => arrow.width);
  assert.ok(widths.every((width, i) => i === 0 || width < widths[i - 1]), String(widths));
});

test("the ends of many arrows stay on the card", () => {
  const {card, arrows} = page(1200, true, 40);
  assert.ok(arrows.every(({head}) => numbers(head)[1] > card.top && numbers(head)[1] < card.top + card.height));
});
