// line_chart.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const CHART_WIDTH = 620, CHART_HEIGHT = 300;
const CHART_MARGIN = {left: 80, right: 26, top: 12, bottom: 44};

/** Draws one line per series over two logarithmic axes, with a crosshair that reads every series. */
class LineChart {
  /**
   * Keeps what to draw. `spec` holds `title`, `series` of {name, colour, points}, `x` and `y` of
   * {label, format, base}; `tooltip` is shared by the page.
   */
  constructor(spec, tooltip) {
    this.spec = spec;
    this.tooltip = tooltip;
    this.series = spec.series.filter(one => one.points.length);
  }

  /** Returns the chart as a figure, with its legend and its values as a table. */
  render() {
    const {title, x, y} = this.spec;
    if (!this.series.length)
      return Dom.html("figure", {}, Dom.html("figcaption", {}, title),
        Dom.html("p", {class: "empty"}, "None of the shown devices was measured for this."));
    const points = this.series.flatMap(one => one.points);
    this.across = new LogScale(points.map(p => p.x), CHART_MARGIN.left,
      CHART_WIDTH - CHART_MARGIN.right, x.base);
    this.up = new LogScale(points.map(p => p.y), CHART_HEIGHT - CHART_MARGIN.bottom,
      CHART_MARGIN.top, y.base);
    this.cross = Dom.svg("line", {class: "cross", y1: CHART_MARGIN.top,
      y2: CHART_HEIGHT - CHART_MARGIN.bottom, visibility: "hidden"});
    const picture = Dom.svg("svg", {
      viewBox: `0 0 ${CHART_WIDTH} ${CHART_HEIGHT}`, role: "img", "aria-label": title,
      pointermove: event => this.read(event, picture), pointerleave: () => this.leave(),
    }, ChartAxes.draw(this.across, this.up, x, y), this.cross, this.series.map(one => this.line(one)));
    return Dom.html("figure", {}, Dom.html("figcaption", {}, title),
      this.series.length > 1 ? this.legend() : "", picture, this.values());
  }

  /** Returns one series as a line with a dot on each measured size. */
  line(one) {
    const at = one.points.map(p => [this.across.at(p.x), this.up.at(p.y)]);
    return Dom.svg("g", {style: `--mark:${one.colour}`},
      Dom.svg("polyline", {class: "line", points: at.map(p => p.join()).join(" ")}),
      at.map(([cx, cy]) => Dom.svg("circle", {class: "dot", cx, cy, r: 4})));
  }

  /** Returns the names of the series beside their line keys. */
  legend() {
    return Dom.html("div", {class: "legend"}, this.series.map(one =>
      Dom.html("span", {}, Dom.html("i", {style: `background:${one.colour}`}), one.name)));
  }

  /** Returns the values as a table that is closed at first. */
  values() {
    const sizes = [...new Set(this.series.flatMap(one => one.points.map(p => p.x)))].sort((a, b) => a - b);
    const {x, y} = this.spec;
    const rows = sizes.map(size => [x.format(size), ...this.series.map(one => {
      const point = one.points.find(p => p.x === size);
      return point ? y.format(point.y) : "–";
    })]);
    const numbers = new Set([0, ...this.series.map((_, i) => i + 1)]);
    return Dom.html("details", {}, Dom.html("summary", {}, "Values"),
      Dom.table([x.label, ...this.series.map(one => one.name)], rows, numbers));
  }

  /** Moves the crosshair to the measured size nearest the pointer and shows every series there. */
  read(event, picture) {
    const box = picture.getBoundingClientRect();
    const pixel = (event.clientX - box.left) / box.width * CHART_WIDTH;
    const sizes = this.series.flatMap(one => one.points.map(p => p.x));
    const near = sizes.reduce((best, size) =>
      Math.abs(this.across.at(size) - pixel) < Math.abs(this.across.at(best) - pixel) ? size : best);
    const x = this.across.at(near);
    this.cross.setAttribute("x1", x);
    this.cross.setAttribute("x2", x);
    this.cross.setAttribute("visibility", "visible");
    const rows = this.series.flatMap(one => one.points.filter(p => p.x === near).map(p =>
      ({value: this.spec.y.format(p.y), name: one.name, colour: one.colour})));
    this.tooltip.show(event.clientX, event.clientY,
      `${this.spec.x.label} ${this.spec.x.format(near)}`, rows);
  }

  /** Takes the crosshair and the values away. */
  leave() {
    this.cross.setAttribute("visibility", "hidden");
    this.tooltip.hide();
  }
}

/** Draws the grid, the tick labels and the titles of two logarithmic axes. */
const ChartAxes = {
  /** Returns the marks of both axes. */
  draw(across, up, x, y) {
    const {left, right, top, bottom} = CHART_MARGIN;
    const floor = CHART_HEIGHT - bottom;
    const rows = up.ticks(5).map(value => [
      Dom.svg("line", {class: "grid", x1: left, x2: CHART_WIDTH - right, y1: up.at(value), y2: up.at(value)}),
      Dom.svg("text", {class: "tick", x: left - 8, y: up.at(value) + 4, "text-anchor": "end"}, y.format(value)),
    ]);
    const columns = across.ticks(8).map(value =>
      Dom.svg("text", {class: "tick", x: across.at(value), y: floor + 18, "text-anchor": "middle"}, x.format(value)));
    return Dom.svg("g", {}, rows.flat(), columns,
      Dom.svg("text", {class: "tick", x: (left + CHART_WIDTH - right) / 2, y: CHART_HEIGHT - 6, "text-anchor": "middle"}, x.label),
      Dom.svg("text", {class: "tick", transform: `translate(12 ${(top + floor) / 2}) rotate(-90)`, "text-anchor": "middle"}, y.label));
  },
};
