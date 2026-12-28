// controls.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Returns what each key does; Escape steps out and Backspace goes back. */
function keysOf({screen, journey}) {
  return {
    "/": () => document.getElementById("search").focus(), "f": () => journey.toggleFocus(), "w": () => journey.whole(),
    "1": () => screen.show("map"), "2": () => screen.show("matrix"),
    "Escape": () => journey.stepOut(), "Backspace": () => journey.back(),
  };
}

/** Wires the search box, the buttons, the lists and the keys to what the app does. */
function listenToControls(app) {
  const keys = keysOf(app);
  listenToSearch(document.getElementById("search"), document.getElementById("matches"), app.screen.tree,
    node => app.journey.goTo(node));
  document.addEventListener("click", event => {
    const control = event.target.closest(
      "[data-view], [data-do], [data-tab], [data-finding], [data-focus], [data-node], summary");
    if (!control || control.closest("#matches")) return;
    press(app, control, event);
  });
  document.addEventListener("keydown", event => {
    if (event.target.id === "search" || event.ctrlKey || event.metaKey) return;
    const act = keys[event.key.length === 1 ? event.key.toLowerCase() : event.key];
    if (!act) return;
    event.preventDefault();
    act();
  });
  let waiting = 0;
  window.addEventListener("resize", () => {
    clearTimeout(waiting);
    waiting = setTimeout(() => app.screen.rebuild(), 150);
  });
}

/** Does what one pressed control says. */
function press({screen, journey, spotlight, acts}, control, event) {
  const {view, tab, finding, focus, node} = control.dataset, act = control.dataset.do;
  if (control.tagName === "SUMMARY") {
    const rule = control.parentElement.dataset.rule;
    if (!rule) return;
    event.preventDefault();
    spotlight.rule(control.parentElement.open ? "" : rule);
  } else if (view) screen.show(view);
  else if (tab) screen.explain(tab);
  else if (finding !== undefined) spotlight.finding(Number(finding));
  else if (focus !== undefined) journey.focus(Number(focus));
  else if (node !== undefined) {
    event.preventDefault();
    journey.goTo(Number(node));
  } else if (act) acts[act]();
}
