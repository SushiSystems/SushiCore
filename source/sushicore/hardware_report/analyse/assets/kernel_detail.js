// kernel_detail.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const DETAIL_HEADINGS = ["Device", "Size", "Time", "Rate", "Unit", "Share", "Limit", "Host", "Launches", "Spread", "Variant", "Kernels run"];

/** Shows one kernel on every device: its rate and its share over the size, and every row. */
class KernelDetail {
  /** Keeps the data and the tooltip. */
  constructor(data, tooltip) {
    this.data = data;
    this.tooltip = tooltip;
  }

  /** Returns what a tooltip says about a row. */
  static readout(row) {
    return [
      {value: Format.percent(row.share), name: `of the ${row.limit} ceiling`},
      {value: `${Format.digits(row.rate)} ${row.unit}`, name: "rate"},
      {value: Format.seconds(row.seconds), name: row.clocked ? "on the device" : "on the host clock"},
      {value: Format.percent(row.hostShare), name: "of the wall time off the device"},
      {value: Format.percent(row.spread), name: "between the quartiles"},
      ...row.variants.map(variant => ({value: variant, name: "variant"})),
    ];
  }

  /** Returns the charts and the table of a kernel. */
  render(kernel) {
    const devices = this.data.active().filter(device => device.kernels.has(kernel));
    const unit = devices[0]?.kernels.get(kernel)[0].unit ?? "";
    const line = value => devices.map(device => ({
      name: device.label, colour: device.colour,
      points: device.kernels.get(kernel).filter(row => value(row) > 0).map(row => ({x: row.size, y: value(row)})),
    }));
    const size = {label: "size", format: Format.size, base: 2};
    const rows = devices.flatMap(device => device.kernels.get(kernel).map(row => [
      device.label, Format.size(row.size), Format.seconds(row.seconds), Format.digits(row.rate),
      row.unit, Format.percent(row.share), row.limit, Format.percent(row.hostShare),
      Format.digits(row.dispatches), Format.percent(row.spread), row.variants.join(", "), row.names.join(", "),
    ]));
    return Dom.html("div", {},
      Dom.html("div", {class: "charts"},
        new LineChart({title: `Rate, ${unit}`, series: line(row => row.rate), x: size,
          y: {label: unit, format: Format.compact, base: 10}}, this.tooltip).render(),
        new LineChart({title: "Share of the device's ceiling", series: line(row => row.share), x: size,
          y: {label: "share of the ceiling", format: Format.percent, base: 10}}, this.tooltip).render()),
      Dom.table(DETAIL_HEADINGS, rows, new Set([1, 2, 3, 5, 7, 8, 9])));
  }
}
