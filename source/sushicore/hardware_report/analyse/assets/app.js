// app.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const bytesPerSecond = value => Format.rate(value, "B/s");

/** The properties measured at several sizes, in the order the page draws them. */
const MEMORY_CURVES = [
  {title: "Read bandwidth over the working set", name: "read_bandwidth", label: "bytes per second",
    format: bytesPerSecond},
  {title: "Copy bandwidth over the working set", name: "copy_bandwidth", label: "bytes per second",
    format: bytesPerSecond},
  {title: "Access latency over the working set", name: "access_latency", label: "time per access",
    format: Format.seconds},
  {title: "Copy from host to device", name: "upload", label: "bytes per second",
    format: bytesPerSecond},
  {title: "Copy from device to host", name: "download", label: "bytes per second",
    format: bytesPerSecond},
];

/** Joins the parts of the page and draws them again when a filter changes. */
class App {
  /** Reads the payload and draws the page. */
  constructor(payload) {
    this.data = new ReportData(payload);
    this.tooltip = new Tooltip(document.getElementById("tooltip"));
    this.state = {text: "", pick: "largest", order: "share", selected: null, all: false};
    const open = kernel => this.open(kernel);
    this.grid = new KernelGrid(this.data, this.tooltip, open);
    this.detail = new KernelDetail(this.data, this.tooltip);
    this.findings = new FindingsList(this.data, open);
    this.table = new DeviceTable(this.data);
    this.choose = open;
    this.listen();
    this.draw();
  }

  /** Connects the filters. */
  listen() {
    const change = (id, name, event) => document.getElementById(id).addEventListener(event, ({target}) => {
      this.state[name] = target.value;
      this.draw();
    });
    change("search", "text", "input");
    change("pick", "pick", "change");
    change("order", "order", "change");
    document.getElementById("more").addEventListener("click", () => {
      this.state.all = true;
      this.draw();
    });
  }

  /** Opens a kernel below the grid and brings it into view. */
  open(kernel) {
    this.state.selected = kernel;
    this.draw();
    document.getElementById("kernel").scrollIntoView({behavior: "smooth", block: "start"});
  }

  /** Draws every section from the state. */
  draw() {
    const put = (id, ...content) => document.getElementById(id).replaceChildren(...content);
    this.tooltip.hide();
    put("devices", ...this.data.devices.map(device => this.chip(device)));
    put("device-table", this.table.render());
    put("finding-list", this.findings.render());
    const grid = this.grid.render(this.state);
    put("grid", grid.element);
    const more = document.getElementById("more");
    more.hidden = grid.drawn === grid.total;
    more.textContent = `Show all ${grid.total} kernels`;
    const kernel = this.state.selected ?? this.data.kernels(this.state.text, this.state.pick, this.state.order)[0];
    document.getElementById("kernel-name").textContent = kernel ?? "No kernel";
    put("kernel-detail", kernel ? this.detail.render(kernel) : "");
    put("rooflines", ...this.data.active().map(device =>
      new RooflineChart(this.data, device, this.tooltip, this.choose).render()));
    put("memory", ...MEMORY_CURVES.map(curve => this.curve(curve)));
  }

  /** Returns the chart of a property the shown devices were measured for at several sizes. */
  curve({title, name, label, format}) {
    return new LineChart({
      title,
      series: this.data.active().map(device =>
        ({name: device.label, colour: device.colour, points: this.data.curve(device, name)})),
      x: {label: "bytes", format: Format.bytes, base: 4},
      y: {label, format, base: 10},
    }, this.tooltip).render();
  }

  /** Returns the button that shows or hides a device. */
  chip(device) {
    return Dom.html("button", {
      "aria-pressed": String(this.data.shown.has(device.index)),
      click: () => { this.data.toggle(device.index); this.draw(); },
    }, Dom.html("i", {style: `background:${device.colour}`}), device.label);
  }
}

if (typeof document !== "undefined")
  new App(JSON.parse(document.getElementById("data").textContent));
