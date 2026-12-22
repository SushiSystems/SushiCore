// navigation.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** How long a flight to a node takes, in milliseconds. */
const FLIGHT_TIME = 420;
/** The part of the window's smaller side the radius of a node flown into takes. */
const FRAMED_SHARE = 0.44;
/** The scale a file is read at. */
const FILE_SCALE = 1.1;

/** Takes the camera to views of the map: a node, or all of it, over a short flight. */
class Navigation {
  /**
   * Keeps the camera, what asks for a frame, and `picture`, which returns the outline, nest and
   * levels on screen with the width and height the map has to show itself in.
   */
  constructor(camera, picture, redraw) {
    this.camera = camera;
    this.picture = picture;
    this.redraw = redraw;
    this.flight = null;
  }

  /** Returns the view that shows the whole map. */
  whole() {
    const {nest, width, height} = this.picture();
    return this.camera.framing(nest.bounds(), width, height);
  }

  /** Returns the view that shows a drawn node: opened when it holds others, else close enough to read. */
  framed(node) {
    const {outline, nest, levels, width, height} = this.picture();
    const up = outline.parent.get(node);
    const above = up > 0 && Number.isFinite(levels.at[up]) ? levels.openScale(up) : 0;
    const holds = outline.children.get(node).length > 0 && Number.isFinite(levels.at[node]);
    const scale = holds
      ? Math.max(levels.openScale(node), FRAMED_SHARE * Math.min(width, height) / nest.r[node])
      : Math.max(above, FILE_SCALE, this.camera.scale);
    return this.camera.centred(nest.ax[node], nest.ay[node], scale, width, height);
  }

  /** Flies into a drawn node; for no node it shows the whole map. */
  open(node) {
    if (node > 0) this.fly(this.framed(node));
    else this.showAll();
  }

  /** Flies back to the whole map. */
  showAll() { this.fly(this.whole()); }

  /** Moves the view to another one over a short time. */
  fly(goal) {
    const from = {scale: this.camera.scale, tx: this.camera.tx, ty: this.camera.ty};
    const flight = this.flight = {};
    const began = performance.now();
    const step = now => {
      if (this.flight !== flight) return;
      const raw = Math.min(1, Math.max(0, (now - began) / FLIGHT_TIME));
      this.camera.set(this.camera.between(from, goal, 1 - Math.pow(1 - raw, 3)));
      this.redraw();
      if (raw < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  /** Ends a flight where it is, as the hand takes the map over. */
  stop() { this.flight = null; }
}
