// controls.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Wires the canvas, the search box, the buttons, the keys and the panel to what the app does. */
function listenToControls(app) {
  listenToPointer(app.canvas, {
    at: (x, y) => app.at(x, y),
    movable: node => app.movable(node),
    hover: node => app.hover(node),
    select: node => app.pick(node),
    open: node => app.open(node),
    move: (node, x, y) => app.drag(node, x, y),
    drop: () => app.drop(),
    pan: (dx, dy) => app.pan(dx, dy),
    zoom: (x, y, factor) => app.zoom(x, y, factor),
  });
  listenToSearch(document.getElementById("search"), document.getElementById("matches"), app.tree,
    node => app.reveal(node));
  listenToButtons(app);
  listenToPanel(app);
  document.addEventListener("keydown", event => {
    if (event.target.id === "search") return;
    if (event.key === "/") { event.preventDefault(); document.getElementById("search").focus(); }
    else if (event.key === "f" || event.key === "F") app.showAll();
    else if (event.key === "Escape") app.back();
  });
  new ResizeObserver(() => app.relevel()).observe(app.canvas);
}

/** Wires the level buttons, the switches and the commands of the toolbar. */
function listenToButtons(app) {
  for (const button of document.querySelectorAll("[data-level]")) {
    button.onclick = () => app.showLevel(button.dataset.level);
  }
  const press = (id, act) => { document.getElementById(id).onclick = act; };
  const toggle = (id, flip) => press(id, event => flip(event.target.classList.toggle("on")));
  toggle("tests", on => app.showTests(on));
  toggle("all-links", on => app.showAllLinks(on));
  toggle("arrows", on => app.showArrows(on));
  press("fit", () => app.showAll());
  press("reset", () => app.resetPlaces());
  press("problems", () => app.showTab("problems"));
}

/** Wires the panel's tabs, its buttons and the nodes its rows and pages link to. */
function listenToPanel(app) {
  app.panel.element.addEventListener("click", event => {
    const control = event.target.closest("[data-tab], [data-do], [data-node]");
    if (!control) return;
    event.preventDefault();
    const {tab, node} = control.dataset;
    if (tab) app.showTab(tab);
    else if (control.dataset.do === "close") app.select(0);
    else if (control.dataset.do === "zoom") app.reveal(app.selected);
    else if (control.dataset.do === "plug") app.plug(app.selected);
    else if (node !== undefined) app.follow(Number(node));
  });
}
