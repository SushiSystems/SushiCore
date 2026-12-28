// pointer.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/**
 * Reads the mouse on a canvas and says what happened: `handlers` has `at`, `hover`, `select`,
 * `open`, `pan` and `zoom`.
 */
function listenToPointer(canvas, handlers) {
  let gesture = null;
  canvas.addEventListener("pointerdown", event => {
    canvas.setPointerCapture(event.pointerId);
    gesture = {x: event.offsetX, y: event.offsetY, node: handlers.at(event.offsetX, event.offsetY), moved: false};
  });
  canvas.addEventListener("pointermove", event => {
    const x = event.offsetX, y = event.offsetY;
    if (!gesture) {
      const node = handlers.at(x, y);
      canvas.classList.toggle("over", node >= 0);
      handlers.hover(node, x, y);
      return;
    }
    const dx = x - gesture.x, dy = y - gesture.y;
    if (!gesture.moved && Math.hypot(dx, dy) < 4) return;
    gesture.moved = true;
    canvas.classList.add("dragging");
    handlers.pan(dx, dy);
    gesture.x = x;
    gesture.y = y;
  });
  canvas.addEventListener("pointerup", () => {
    if (gesture && !gesture.moved) handlers.select(gesture.node);
    gesture = null;
    canvas.classList.remove("dragging");
  });
  canvas.addEventListener("pointerleave", () => { if (!gesture) handlers.hover(-1); });
  canvas.addEventListener("dblclick", event => handlers.open(handlers.at(event.offsetX, event.offsetY)));
  canvas.addEventListener("wheel", event => {
    event.preventDefault();
    const step = event.deltaMode === 1 ? event.deltaY * 30 : event.deltaY;
    handlers.zoom(event.offsetX, event.offsetY, Math.exp(-step * (event.ctrlKey ? 0.01 : 0.0016)));
  }, {passive: false});
}
