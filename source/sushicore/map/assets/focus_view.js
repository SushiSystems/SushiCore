// focus_view.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** One node in the middle, its users on the left and what it depends on at the right, joined by arrows. */
class FocusView {
  /** Keeps the page's element and what writes the page of a node. */
  constructor(element, parts) {
    this.element = element;
    this.page = new FocusPage(parts);
    this.whole = {in: false, out: false};
    this.shown = -1;
    element.addEventListener("click", event => {
      const more = event.target.closest("[data-more]");
      if (!more) return;
      this.whole[more.dataset.more] = true;
      this.render(this.state);
    });
    element.addEventListener("scroll", () => this.tie());
    this.sizes = new ResizeObserver(() => this.tie());
    this.sizes.observe(element);
  }

  /** Has nothing to lay out before it is drawn. */
  rebuild() {}

  /** Has no camera: the node a person goes to is the one in the middle. */
  reveal() {}

  /** Shows the selected node of a state between its users and what it depends on. */
  render(state) {
    if (state.selected !== this.shown) this.whole = {in: false, out: false};
    this.state = state;
    this.shown = state.selected;
    const node = state.selected;
    if (!node) {
      this.element.innerHTML = `<p class="empty">Choose a module on the map or search for one.</p>`;
      return;
    }
    this.element.innerHTML = this.page.html(node, state.selection, this.whole);
    this.tie();
  }

  /** Draws the arrows for the places the card and the rows have now. */
  tie() {
    const svg = this.element.querySelector("svg"), columns = this.element.querySelector(".columns");
    if (!svg || !this.element.clientWidth) return;
    const page = columns.getBoundingClientRect();
    const place = element => {
      const {left, right, top, height} = element.getBoundingClientRect();
      return {left: left - page.left, right: right - page.left, top: top - page.top, height};
    };
    const card = place(this.element.querySelector(".middle")), drawn = [];
    for (const side of ["in", "out"]) {
      const rows = [...this.element.querySelectorAll(`.end[data-side="${side}"]`)];
      const boxes = rows.map(row => ({...place(row), share: Number(row.dataset.share)}));
      focusArrows(card, boxes, side === "in").forEach(({body, head, width}, i) => {
        const look = rows[i].dataset.severity || side;
        drawn.push(`<g class="${look}"><path d="${body}" stroke-width="${width}"/><path class="head" d="${head}"/></g>`);
      });
    }
    svg.setAttribute("width", page.width);
    svg.setAttribute("height", page.height);
    svg.innerHTML = drawn.join("");
  }
}
