// board.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** A closed node opens while its width on screen grows from the first to the second of these. */
const OPENS_AT = 300, OPEN_AT = 390;
/** The smallest letters of a name; a box too low for them has none. */
const SMALLEST_LETTERS = 8.5;

/** Draws the map: the folders laid open, the boxes in them, and what is lit. */
class Board {
  /** Keeps the canvas and the camera the map is seen through. */
  constructor(canvas, camera) {
    this.canvas = canvas;
    this.camera = camera;
    this.context = canvas.getContext("2d");
    this.drawn = [];
  }

  /** Draws a scene: its blocks and what is selected, active, lit, unplugged and spotlighted. */
  draw(scene) {
    const context = this.context, [width, height] = fitCanvas(this.canvas, context);
    context.clearRect(0, 0, width, height);
    this.drawn = [];
    this.list(scene, 0, 1, width, height);
    for (const item of this.drawn) this.drawItem(scene, item);
    drawThreads(context, scene, node => this.onScreen(scene, node));
    for (const item of this.drawn) if (scene.named.has(item.node) && !item.written) this.writeTag(scene, item);
    context.globalAlpha = 1;
  }

  /** Lists what is on screen in the sheet of a node, and in the sheets that have opened in it. */
  list(scene, sheet, alpha, width, height) {
    const {blocks, outline} = scene;
    for (const node of blocks.within(sheet)) {
      const box = blocks.box.get(node), [x, y] = this.camera.toScreen(box.x, box.y);
      const w = box.w * this.camera.scale, h = box.h * this.camera.scale;
      if (x + w < 0 || y + h < 0 || x > width || y > height) continue;
      const holds = !box.open && outline.children.get(node).length > 0;
      const open = holds ? Math.min(1, Math.max(0, (w - OPENS_AT) / (OPEN_AT - OPENS_AT))) : 0;
      const letters = box.unit * this.camera.scale;
      this.drawn.push({node, x, y, w, h, alpha, open, laid: box.open, letters, holds});
      if (open > 0) this.list(scene, node, alpha * open, width, height);
    }
  }

  /** Draws one box or folder with its name, its mark and its rim. */
  drawItem(scene, item) {
    const context = this.context, {node, x, y, w, h} = item, shown = scene.strength(node);
    const frame = item.laid || item.open >= 0.5;
    context.globalAlpha = item.alpha * (frame ? 1 : shown);
    context.beginPath();
    context.roundRect(x, y, w, h, Math.min(6, h / 5));
    context.fillStyle = frame ? INK.band : scene.fill(node);
    context.fill();
    const rim = scene.rim(node);
    context.strokeStyle = rim || INK.rim;
    context.lineWidth = rim ? 2 : 1;
    context.setLineDash(scene.unplugged.has(node) ? [5, 4] : []);
    if (rim || frame || w > 24) context.stroke();
    context.setLineDash([]);
    if (frame) this.writeHeading(scene, item);
    else this.writeName(scene, item);
  }

  /** Writes the name of an open node in its top left corner. */
  writeHeading(scene, item) {
    const context = this.context, {node, w} = item, left = Math.max(item.x, 0);
    const strip = HEAD * scene.blocks.headingUnit(node) * this.camera.scale;
    const size = Math.min(15, Math.max(8.5, strip * 0.55));
    if (strip < 9 || item.y < -strip / 2) return;
    context.font = `600 ${size}px ${FONT}`;
    context.textAlign = "left";
    context.textBaseline = "top";
    context.fillStyle = scene.selected === node ? INK.focus : INK.muted;
    const room = item.x + w - left - 16, y = item.y + (strip - size) / 2;
    const text = clipped(context, scene.outline.label.get(node), room);
    context.fillText(text, left + 9, y);
    item.written = true;
    const count = scene.count(node), at = left + 17 + context.measureText(text).width;
    context.font = `${size - 2}px ${FONT}`;
    if (at + context.measureText(count).width < item.x + w - 90) context.fillText(count, at, y + 1.5);
  }

  /** Writes the name of a closed node on at most two lines, with the mark of its findings. */
  writeName(scene, item) {
    const context = this.context, {node, x, y, w, h} = item;
    const size = Math.min(13, Math.max(SMALLEST_LETTERS, 12.5 * item.letters));
    const mark = scene.mark(node);
    if (mark) {
      context.font = `${Math.max(7, Math.min(12, h * 0.3))}px ${FONT}`;
      context.textAlign = "right";
      context.textBaseline = "top";
      context.fillStyle = INK[mark];
      context.fillText(MARK[mark], x + w - Math.min(5, w * 0.05), y + Math.min(3, h * 0.08));
    }
    if (h < size * 1.1 || w < size * 3 || item.open > 0.3) return;
    context.font = `${size}px ${FONT}`;
    context.textAlign = "center";
    context.textBaseline = "middle";
    context.fillStyle = INK.text;
    const lines = wrapped(context, scene.outline.label.get(node), w - 6, h > size * 2.1 ? 2 : 1);
    lines.forEach((line, i) => {
      context.fillText(line, x + w / 2, y + h / 2 + (i - (lines.length - 1) / 2) * size * 1.08);
    });
    item.written = !lines.some(line => line.endsWith("\u2026"));
  }

  /** Writes the whole name of a spotlighted node above its box, where the box has no room for it. */
  writeTag(scene, {node, x, y}) {
    const context = this.context, name = scene.outline.label.get(node);
    context.globalAlpha = 1;
    context.font = `600 12px ${FONT}`;
    const width = context.measureText(name).width + 10, left = Math.max(x, 0), top = Math.max(y - 21, 0);
    context.fillStyle = INK.band;
    context.beginPath();
    context.roundRect(left, top, width, 18, 4);
    context.fill();
    context.textAlign = "left";
    context.textBaseline = "middle";
    context.fillStyle = INK.focus;
    context.fillText(name, left + 5, top + 9.5);
  }

  /** Returns the box of a drawn node on screen, wherever the camera is. */
  onScreen(scene, node) {
    const box = scene.blocks.boxOf(node), [x, y] = this.camera.toScreen(box.x, box.y);
    return {x, y, w: box.w * this.camera.scale, h: box.h * this.camera.scale};
  }

  /** Returns the innermost node of the last frame under a screen point, or -1. */
  at(x, y) {
    for (let i = this.drawn.length - 1; i >= 0; i--) {
      const one = this.drawn[i];
      if (one.alpha >= 0.5 && x >= one.x && x <= one.x + one.w && y >= one.y && y <= one.y + one.h) return one.node;
    }
    return -1;
  }
}

/** Matches a canvas to its size on the page at the screen's sharpness, and returns that size. */
function fitCanvas(canvas, context) {
  const ratio = window.devicePixelRatio || 1, width = canvas.clientWidth, height = canvas.clientHeight;
  if (canvas.width !== Math.round(width * ratio) || canvas.height !== Math.round(height * ratio)) {
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
  }
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  return [width, height];
}
