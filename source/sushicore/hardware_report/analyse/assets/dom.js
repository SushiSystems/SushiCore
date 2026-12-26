// dom.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const SVG_SPACE = "http://www.w3.org/2000/svg";

/** Builds the page's elements; every text goes in as text, since a report is written elsewhere. */
const Dom = {
  /** Returns an HTML element with attributes and children; a child that is no node becomes text. */
  html(name, attributes = {}, ...children) {
    return Dom.fill(document.createElement(name), attributes, children);
  },

  /** Returns an SVG element with attributes and children. */
  svg(name, attributes = {}, ...children) {
    return Dom.fill(document.createElementNS(SVG_SPACE, name), attributes, children);
  },

  /** Sets attributes and listeners on an element and adds its children. */
  fill(element, attributes, children) {
    for (const [name, value] of Object.entries(attributes)) {
      if (typeof value === "function") element.addEventListener(name, value);
      else if (value !== null && value !== undefined) element.setAttribute(name, value);
    }
    element.append(...children.flat());
    return element;
  },

  /** Returns a table of texts; the columns named in `numbers` are set flush right. */
  table(headings, rows, numbers = new Set()) {
    const cell = (name, text, column) =>
      Dom.html(name, {class: numbers.has(column) ? "number" : null}, text);
    return Dom.html("div", {class: "scroll"}, Dom.html("table", {},
      Dom.html("thead", {}, Dom.html("tr", {}, headings.map((text, i) => cell("th", text, i)))),
      Dom.html("tbody", {}, rows.map(row =>
        Dom.html("tr", {}, row.map((text, i) => cell("td", text, i)))))));
  },
};
