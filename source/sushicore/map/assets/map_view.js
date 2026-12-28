// map_view.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** The room left around a node the camera frames, in pixels. */
const FRAME_ROOM = 28;
/** The least width and height the camera frames for, in pixels, however little of the map is left uncovered. */
const LEAST_FRAME = 80;
/** The largest scale the whole map or several modules are shown at. */
const LARGEST_FIT = 1.6;

/** The map of the whole repository, which opens into modules and files as it is zoomed. */
class MapView {
  /** Keeps the canvas and what is told of a hover, a choice and a step into a node; `covered` is asked for the hidden width. */
  constructor(element, {tree, data, findings}, handlers) {
    this.element = element;
    this.canvas = element.querySelector("canvas");
    this.tree = tree;
    this.data = data;
    this.findings = findings;
    this.covered = handlers.covered;
    this.camera = new Camera();
    this.board = new Board(this.canvas, this.camera);
    this.flight = new Flight(this.camera, () => this.redraw());
    this.pending = false;
    listenToPointer(this.canvas, {
      at: (x, y) => this.board.at(x, y),
      hover: handlers.hover,
      select: handlers.select,
      open: handlers.enter,
      pan: (dx, dy) => this.move(() => this.camera.pan(dx, dy)),
      zoom: (x, y, factor) => this.move(() => this.camera.zoomAt(x, y, factor)),
    });
  }

  /** Lays the map out anew for the outline and the graph of a state, and shows all of it. */
  rebuild(state) {
    const {clientWidth: width, clientHeight: height} = this.canvas;
    const edges = this.data.includes.concat(this.data.links);
    this.parts = {
      outline: state.outline, graph: state.graph, findings: this.findings,
      blocks: new Blocks(state.outline, edges, this.data.tiers, Math.max(200, width), Math.max(200, height)),
    };
    this.flight.stop();
    const whole = this.framing([]);
    this.camera.limit(whole.scale * 0.6, whole.scale * 2000);
    this.camera.set(whole);
  }

  /** Draws a state. */
  render(state) {
    this.state = state;
    this.redraw();
  }

  /** Flies to where all of some tree nodes are in the window; for none it shows the whole map. */
  reveal(nodes) {
    const drawn = nodes.map(node => this.parts.outline.stands[node]).filter(node => node > 0);
    this.flight.to(this.framing(drawn));
  }

  /** Returns the view that shows drawn nodes, a single file with room for the ones around it. */
  framing(nodes) {
    const boxes = (nodes.length ? nodes : [0]).map(node => this.parts.blocks.boxOf(node));
    const left = Math.min(...boxes.map(box => box.x)), right = Math.max(...boxes.map(box => box.x + box.w));
    const top = Math.min(...boxes.map(box => box.y)), bottom = Math.max(...boxes.map(box => box.y + box.h));
    const room = nodes.length === 1 && this.tree.kind[nodes[0]] === FILE ? 4 : nodes.length > 1 ? 1.15 : 1;
    const width = Math.max(LEAST_FRAME, this.canvas.clientWidth - this.covered());
    const height = Math.max(LEAST_FRAME, this.canvas.clientHeight);
    const scale = Math.min(nodes.length === 1 ? Infinity : LARGEST_FIT,
      (width - FRAME_ROOM) / ((right - left) * room), (height - FRAME_ROOM) / ((bottom - top) * room));
    return this.camera.centred((left + right) / 2, (top + bottom) / 2, scale, width, height);
  }

  /** Moves the camera by hand. */
  move(change) {
    this.flight.stop();
    change();
    this.redraw();
  }

  /** Asks for one frame. */
  redraw() {
    if (this.pending || !this.state) return;
    this.pending = true;
    requestAnimationFrame(() => {
      this.pending = false;
      this.board.draw(new MapScene(this.tree, this.parts, this.state));
    });
  }
}
