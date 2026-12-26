// device_table.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const DEVICE_HEADINGS = ["Device", "Machine", "FLOAT32", "FLOAT64", "HALF", "HALF on matrix units", "Copy", "Launch", "Round trip", "Programs", "Rows"];

/** Shows what each device was measured to do, and everything it states about itself. */
class DeviceTable {
  /** Keeps the data. */
  constructor(data) {
    this.data = data;
  }

  /** Returns the ceilings of the shown devices as a table, and their facts below it. */
  render() {
    const devices = this.data.active();
    const rate = (device, dtype, name = "compute") =>
      Format.rate(this.data.property(device, name, dtype), "FLOP/s");
    const rows = devices.map(device => {
      const finished = device.programs.filter(run => run.complete).length;
      return [
        device.label, device.machine, rate(device, "FLOAT32"), rate(device, "FLOAT64"), rate(device, "HALF"),
        rate(device, "HALF", "matrix_compute"),
        Format.rate(this.data.largest(device, "copy_bandwidth"), "B/s"),
        Format.seconds(this.data.property(device, "launch")),
        Format.seconds(this.data.property(device, "round_trip")),
        `${finished} of ${device.programs.length}`, String(device.rows.length),
      ];
    });
    const names = [...new Set(devices.flatMap(device => Object.keys(device.facts)))].sort();
    const facts = names.map(name => [name, ...devices.map(device => DeviceTable.fact(device.facts[name]))]);
    return Dom.html("div", {}, Dom.table(DEVICE_HEADINGS, rows, new Set([2, 3, 4, 5, 6, 7, 8, 9, 10])),
      Dom.html("details", {}, Dom.html("summary", {}, "Everything the devices state about themselves"),
        Dom.table(["Fact", ...devices.map(device => device.label)], facts)));
  }

  /** Returns a fact as text. */
  static fact(value) {
    if (value === undefined) return "–";
    return Array.isArray(value) ? value.join(", ") : String(value);
  }
}
