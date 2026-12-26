// kernel_grid.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const RAMP_STEPS = 7;
/** The rows drawn at first; a button brings the rest. */
const GRID_ROWS = 40;

/** Draws one line per kernel and one cell per device, coloured by the share of the ceiling. */
class KernelGrid {
  /** Keeps the data and the tooltip; `choose` receives the kernel of a cell that is opened. */
  constructor(data, tooltip, choose) {
    this.data = data;
    this.tooltip = tooltip;
    this.choose = choose;
  }

  /** Returns the step of the ramp a share is drawn in. */
  static step(share) {
    return Math.min(RAMP_STEPS - 1, Math.max(0, Math.floor(share * RAMP_STEPS)));
  }

  /** Returns the grid for a filter; `selected` is the kernel that is open below it. */
  render({text, pick, order, selected, all}) {
    const devices = this.data.active();
    const kernels = this.data.kernels(text, pick, order);
    const drawn = all ? kernels : kernels.slice(0, GRID_ROWS);
    const head = Dom.html("tr", {}, Dom.html("th", {}, "Kernel"),
      devices.map(device => Dom.html("th", {class: "device"},
        Dom.html("i", {style: `background:${device.colour}`}), device.label)));
    const lines = drawn.map(kernel => Dom.html("tr", {class: kernel === selected ? "selected" : null},
      Dom.html("th", {scope: "row"}, Dom.html("button", {click: () => this.choose(kernel)}, kernel)),
      devices.map(device => this.cell(kernel, device, pick))));
    return {
      total: kernels.length,
      drawn: drawn.length,
      element: Dom.html("div", {class: "scroll"}, Dom.html("table", {class: "grid"},
        Dom.html("thead", {}, head), Dom.html("tbody", {}, lines))),
    };
  }

  /** Returns the cell of a kernel on a device; one with no share shows its rate uncoloured. */
  cell(kernel, device, pick) {
    const row = this.data.cell(kernel, device, pick);
    if (!row) return Dom.html("td", {class: "none", title: this.data.absence(kernel, device)}, "–");
    const judged = row.share !== null;
    const text = judged ? Format.percent(row.share) : `${Format.digits(row.rate)} ${row.unit}`;
    const title = `${kernel} at size ${row.size}, ${device.label}`;
    const show = target => this.tooltip.showAt(target, title, KernelDetail.readout(row));
    return Dom.html("td", {
      class: judged ? "cell" : "plain", tabindex: 0,
      style: judged ? `--fill:var(--ramp-${KernelGrid.step(row.share)});--ink:var(--ramp-ink-${KernelGrid.step(row.share)})` : null,
      pointerenter: event => show(event.currentTarget), pointerleave: () => this.tooltip.hide(),
      focus: event => show(event.currentTarget), blur: () => this.tooltip.hide(),
      click: () => this.choose(kernel),
      keydown: event => { if (event.key === "Enter") this.choose(kernel); },
    }, text);
  }
}
