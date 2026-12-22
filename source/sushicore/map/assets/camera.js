// camera.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const ROOM_AROUND = 120, LARGEST_FIT = 1.9;

/** Turns map coordinates into screen coordinates: a scale and a shift. */
class Camera {
  /** Starts at the map's origin, unscaled. */
  constructor() {
    this.scale = 1;
    this.tx = 0;
    this.ty = 0;
    this.smallest = 0.001;
    this.largest = 12;
  }

  /** Returns the screen point of a map point. */
  toScreen(x, y) { return [x * this.scale + this.tx, y * this.scale + this.ty]; }

  /** Returns the map point under a screen point. */
  toWorld(x, y) { return [(x - this.tx) / this.scale, (y - this.ty) / this.scale]; }

  /** Shifts the picture by a screen distance. */
  pan(dx, dy) {
    this.tx += dx;
    this.ty += dy;
  }

  /** Keeps the scale between two bounds from now on. */
  limit(smallest, largest) {
    this.smallest = smallest;
    this.largest = largest;
  }

  /** Scales by a factor while the point under the pointer stays where it is. */
  zoomAt(x, y, factor) {
    const next = Math.min(this.largest, Math.max(this.smallest, this.scale * factor));
    this.tx = x - (x - this.tx) * next / this.scale;
    this.ty = y - (y - this.ty) * next / this.scale;
    this.scale = next;
  }

  /** Returns the view that shows a box of the map in the middle of an area, with room around it. */
  framing([left, top, right, bottom], width, height) {
    const scale = Math.min(LARGEST_FIT, (width - ROOM_AROUND) / (right - left), (height - ROOM_AROUND) / (bottom - top));
    return this.centred((left + right) / 2, (top + bottom) / 2, Math.max(0.001, scale), width, height);
  }

  /** Returns the view that puts a map point in the middle of an area at a scale. */
  centred(x, y, scale, width, height) {
    return {scale, tx: width / 2 - x * scale, ty: height / 2 - y * scale};
  }

  /** Takes a view over. */
  set({scale, tx, ty}) {
    this.scale = scale;
    this.tx = tx;
    this.ty = ty;
  }

  /** Returns the view a part `t` of the way between two, the zoom at an even pace. */
  between(from, to, t) {
    const scale = from.scale * Math.pow(to.scale / from.scale, t);
    const u = to.scale === from.scale ? t : (scale - from.scale) / (to.scale - from.scale);
    return {scale, tx: from.tx + (to.tx - from.tx) * u, ty: from.ty + (to.ty - from.ty) * u};
  }
}
