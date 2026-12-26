// roofline_chart.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** The element types a roof is drawn for, each with its colour; three stay apart in a scatter. */
const ROOF_TYPES = [["FLOAT32", "var(--series-1)"], ["FLOAT64", "var(--series-2)"], ["HALF", "var(--series-3)"]];
/** The properties that are compute rates, each with what its roof is called beside the type. */
const ROOF_RATES = [["compute", ""], ["matrix_compute", " matrix unit"]];
const REAL_TYPES = {COMPLEX32: "FLOAT32", COMPLEX64: "FLOAT64"};
/** The pointer reads the nearest row within this many units of the drawing. */
const REACH = 24;

/** Draws the rows of one device under its measured roofs: work per byte against work per second. */
class RooflineChart {
  /** Keeps the device; `choose` receives the kernel of a row that is clicked. */
  constructor(data, device, tooltip, choose) {
    this.device = device;
    this.tooltip = tooltip;
    this.choose = choose;
    const memory = Math.max(data.largest(device, "copy_bandwidth") ?? 0,
      data.largest(device, "read_bandwidth") ?? 0);
    this.roofs = ROOF_RATES.flatMap(([rate, called]) => ROOF_TYPES.map(([dtype, colour]) =>
      ({name: `${dtype}${called}`, colour, memory, compute: data.property(device, rate, dtype)})))
      .filter(roof => roof.compute && roof.memory);
    this.rows = device.rows.filter(row => row.operations > 0 && row.bytes > 0 && row.seconds > 0)
      .map(row => ({row, x: row.operations / row.bytes, y: row.operations / row.seconds,
        colour: ROOF_TYPES.find(([dtype]) => dtype === (REAL_TYPES[row.dtype] ?? row.dtype))?.[1] ?? "var(--ink-2)"}));
  }

  /** Returns the chart as a figure, or a note when the device has no roof or no costed row. */
  render() {
    const title = `Roofline of ${this.device.label}`;
    if (!this.roofs.length || !this.rows.length)
      return Dom.html("figure", {}, Dom.html("figcaption", {}, title), Dom.html("p", {class: "empty"},
        "The device has no measured ceiling, or no row stated its work."));
    const corners = this.roofs.map(roof => roof.compute / roof.memory);
    const xs = [...this.rows.map(p => p.x), ...corners.map(x => x * 4)];
    this.across = new LogScale(xs, CHART_MARGIN.left, CHART_WIDTH - CHART_MARGIN.right, 10);
    this.up = new LogScale([...this.rows.map(p => p.y), ...this.roofs.map(roof => roof.compute)],
      CHART_HEIGHT - CHART_MARGIN.bottom, CHART_MARGIN.top, 10);
    const picture = Dom.svg("svg", {
      viewBox: `0 0 ${CHART_WIDTH} ${CHART_HEIGHT}`, role: "img", "aria-label": title,
      pointermove: event => this.read(event, picture), pointerleave: () => this.tooltip.hide(),
      click: event => this.pick(event, picture),
    }, ChartAxes.draw(this.across, this.up,
      {label: "operations per byte", format: Format.compact},
      {label: "operations per second", format: Format.compact}),
    this.roofs.map(roof => this.roof(roof)),
    this.rows.map(p => Dom.svg("circle", {class: "dot", style: `--mark:${p.colour}`, r: 4,
      cx: this.across.at(p.x), cy: this.up.at(p.y)})));
    return Dom.html("figure", {}, Dom.html("figcaption", {}, title),
      Dom.html("div", {class: "legend"}, this.roofs.map(roof => Dom.html("span", {},
        Dom.html("i", {style: `background:${roof.colour}`}),
        `${roof.name} roof ${Format.rate(roof.compute, "FLOP/s")}`))), picture);
  }

  /** Returns one roof: the bandwidth slope up to the corner, then the compute rate. */
  roof({compute, memory, colour}) {
    const corner = compute / memory;
    const low = Math.max(this.across.value(CHART_MARGIN.left),
      this.up.value(CHART_HEIGHT - CHART_MARGIN.bottom) / memory);
    const high = this.across.value(CHART_WIDTH - CHART_MARGIN.right);
    const points = [[low, low * memory], [corner, compute], [high, compute]]
      .map(([x, y]) => `${this.across.at(x)},${this.up.at(y)}`).join(" ");
    return Dom.svg("polyline", {class: "roof", points, style: `--mark:${colour}`});
  }

  /** Returns the row nearest the pointer, or null when none is within reach. */
  nearest(event, picture) {
    const box = picture.getBoundingClientRect();
    const scale = CHART_WIDTH / box.width;
    const x = (event.clientX - box.left) * scale, y = (event.clientY - box.top) * scale;
    const distance = p => Math.hypot(this.across.at(p.x) - x, this.up.at(p.y) - y);
    const near = this.rows.reduce((best, p) => distance(p) < distance(best) ? p : best);
    return distance(near) <= REACH ? near.row : null;
  }

  /** Shows the row nearest the pointer. */
  read(event, picture) {
    const row = this.nearest(event, picture);
    if (!row) return this.tooltip.hide();
    this.tooltip.show(event.clientX, event.clientY, `${row.kernel} ${row.size}`,
      KernelDetail.readout(row));
  }

  /** Opens the kernel of the row nearest a click. */
  pick(event, picture) {
    const row = this.nearest(event, picture);
    if (row) this.choose(row.kernel);
  }
}
