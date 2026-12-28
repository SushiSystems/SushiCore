// flight.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** How long a flight takes, in milliseconds. */
const FLIGHT_TIME = 450;

/** Takes a camera from one view to another over a short time, so that the eye can follow. */
class Flight {
  /** Keeps the camera and what asks for a frame. */
  constructor(camera, redraw) {
    this.camera = camera;
    this.redraw = redraw;
    this.current = null;
  }

  /** Moves the view to a goal. */
  to(goal) {
    const from = {scale: this.camera.scale, tx: this.camera.tx, ty: this.camera.ty};
    const flight = this.current = {}, began = performance.now();
    const step = now => {
      if (this.current !== flight) return;
      const raw = Math.min(1, Math.max(0, (now - began) / FLIGHT_TIME));
      this.camera.set(this.camera.between(from, goal, 1 - Math.pow(1 - raw, 3)));
      this.redraw();
      if (raw < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  /** Ends a flight where it is, as the hand takes the map over. */
  stop() { this.current = null; }
}
