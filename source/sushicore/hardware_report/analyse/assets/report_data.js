// report_data.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Colours are given to the first eight devices, and a later one is drawn in the plain ink. */
const COLOUR_COUNT = 8;
const PICKS = {
  largest: rows => rows[rows.length - 1],
  worst: rows => ReportData.byShare(rows)[0],
  best: rows => ReportData.byShare(rows).pop(),
};

/** Answers the questions the page asks of its data, over the devices that are shown. */
class ReportData {
  /** Reads the payload `report_page.py` wrote. */
  constructor(payload) {
    this.payload = payload;
    this.devices = payload.devices.map((device, index) => ({
      ...device,
      index,
      colour: index < COLOUR_COUNT ? `var(--series-${index + 1})` : "var(--ink-2)",
      kernels: ReportData.group(device.rows),
    }));
    this.shown = new Set(this.devices.map(device => device.index));
  }

  /** Returns rows by kernel, each list from the smallest size to the largest. */
  static group(rows) {
    const found = new Map();
    for (const row of rows) {
      if (!found.has(row.kernel)) found.set(row.kernel, []);
      found.get(row.kernel).push(row);
    }
    for (const list of found.values()) list.sort((a, b) => a.size - b.size);
    return found;
  }

  /** Returns the rows with a share, the lowest first; all of them when none has one. */
  static byShare(rows) {
    const judged = rows.filter(row => row.share !== null);
    return (judged.length ? judged : [...rows]).sort((a, b) => (a.share ?? 0) - (b.share ?? 0));
  }

  /** Returns the devices that are shown, in their order. */
  active() {
    return this.devices.filter(device => this.shown.has(device.index));
  }

  /** Shows a hidden device or hides a shown one; the last shown device stays. */
  toggle(index) {
    if (!this.shown.has(index)) this.shown.add(index);
    else if (this.shown.size > 1) this.shown.delete(index);
  }

  /** Returns the row that stands for a kernel on a device under a pick, or null. */
  cell(kernel, device, pick) {
    const rows = device.kernels.get(kernel);
    return rows ? PICKS[pick](rows) : null;
  }

  /** Returns why a device has no row for a kernel. */
  absence(kernel, device) {
    const skip = device.skips.find(one => one.kernel === kernel);
    return skip ? `skipped: ${skip.reason}` : "not measured";
  }

  /**
   * Returns the kernels whose name holds `text`, the one with the lowest share on a shown device
   * first and the ones with no share last; "name" sorts by name.
   */
  kernels(text, pick, order) {
    const wanted = text.trim().toLowerCase();
    const names = new Set();
    for (const device of this.active()) for (const name of device.kernels.keys()) names.add(name);
    const found = [...names].filter(name => name.toLowerCase().includes(wanted)).sort();
    if (order === "name") return found;
    const lowest = new Map(found.map(name => [name, Math.min(...this.active().map(
      device => this.cell(name, device, pick)?.share ?? Infinity))]));
    return found.sort((a, b) => {
      const left = lowest.get(a), right = lowest.get(b);
      return left === right ? 0 : left - right;
    });
  }

  /** Returns the findings about shown devices; one about no measured device is always there. */
  findings() {
    const known = new Map(this.devices.map(device => [device.label, device.index]));
    return this.payload.findings.filter(
      finding => !known.has(finding.device) || this.shown.has(known.get(finding.device)));
  }

  /** Returns a measured property of a device as points of size and value. */
  curve(device, name) {
    return device.characteristics.filter(one => one.name === name && one.size !== null)
      .map(one => ({x: one.size, y: one.value})).sort((a, b) => a.x - b.x);
  }

  /** Returns a measured property at its largest size, or at none when it has no size, or null. */
  largest(device, name) {
    return this.curve(device, name).pop()?.y ?? this.property(device, name);
  }

  /** Returns a single measured property of a device, or null. */
  property(device, name, dtype = null) {
    return device.characteristics.find(one => one.name === name && one.dtype === dtype)?.value ?? null;
  }
}
