// tooltip.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Shows the values under the pointer or the focus, beside it and inside the window. */
class Tooltip {
  /** Uses `element` as the box. */
  constructor(element) {
    this.element = element;
  }

  /** Shows a title and rows of value, name and an optional line colour at a window position. */
  show(x, y, title, rows) {
    this.element.replaceChildren(
      Dom.html("strong", {}, title),
      ...rows.map(row => Dom.html("div", {class: "row"},
        Dom.html("i", {style: row.colour ? `background:${row.colour}` : "visibility:hidden"}),
        Dom.html("b", {}, row.value), Dom.html("span", {}, row.name))));
    this.element.hidden = false;
    const box = this.element.getBoundingClientRect();
    const left = x + 14 + box.width > innerWidth ? x - 14 - box.width : x + 14;
    this.element.style.left = `${Math.max(4, left)}px`;
    this.element.style.top = `${Math.min(y + 14, innerHeight - box.height - 4)}px`;
  }

  /** Shows the box at the middle of an element that has the focus. */
  showAt(target, title, rows) {
    const box = target.getBoundingClientRect();
    this.show(box.left + box.width / 2, box.top + box.height / 2, title, rows);
  }

  /** Hides the box. */
  hide() {
    this.element.hidden = true;
  }
}
