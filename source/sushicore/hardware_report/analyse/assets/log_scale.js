// log_scale.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Places positive values along an axis so that equal ratios take equal distances. */
class LogScale {
  /** Maps the span of `values` onto the pixels `from` to `to`; `base` spaces the ticks. */
  constructor(values, from, to, base) {
    const known = values.filter(value => value > 0);
    const low = Math.min(...known), high = Math.max(...known);
    this.base = base;
    this.first = Math.floor(Math.log(low) / Math.log(base) + 1e-9);
    this.last = Math.ceil(Math.log(high) / Math.log(base) - 1e-9);
    if (this.first === this.last) this.last++;
    this.from = from;
    this.to = to;
  }

  /** Returns the pixel of a value. */
  at(value) {
    const position = Math.log(value) / Math.log(this.base);
    return this.from + (position - this.first) / (this.last - this.first) * (this.to - this.from);
  }

  /** Returns the value at a pixel. */
  value(pixel) {
    const share = (pixel - this.from) / (this.to - this.from);
    return this.base ** (this.first + share * (this.last - this.first));
  }

  /** Returns at most `most` powers of the base, evenly spaced. */
  ticks(most) {
    const step = Math.max(1, Math.ceil((this.last - this.first) / most));
    const found = [];
    for (let power = this.first; power <= this.last; power += step) found.push(this.base ** power);
    return found;
  }
}
