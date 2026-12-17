// page.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.
"use strict";

const data = JSON.parse(document.getElementById("data").textContent);
const FOLDER = 0, MODULE = 1, FILE = 2;
const FILE_W = 230, FILE_H = 28, PAD = 18, GAP = 26, HEAD = 44;
const OUT = "#4f8cff", IN = "#ff9f43";

/** The folder, module and file tree; node 0 is the repository root. */
class Tree {
  constructor(rows, moduleKinds) {
    this.size = rows.length;
    this.parent = rows.map(row => row[0]);
    this.name = rows.map(row => row[1]);
    this.kind = rows.map(row => row[2]);
    this.moduleKind = rows.map((row, i) => moduleKinds[i] || null);
    this.children = rows.map(() => []);
    rows.forEach((row, i) => { if (row[0] >= 0) this.children[row[0]].push(i); });
    this.path = new Array(this.size);
    this.enter = new Int32Array(this.size);
    this.leave = new Int32Array(this.size);
    this.files = new Int32Array(this.size);
    this.owner = new Int32Array(this.size);
    this.hasModuleBelow = new Uint8Array(this.size);
    this.byPath = new Map();
    let clock = 0;
    const walk = (i, owner) => {
      const p = this.parent[i];
      this.path[i] = p < 0 ? "" : (this.path[p] ? this.path[p] + "/" : "") + this.name[i];
      this.byPath.set(this.path[i], i);
      this.owner[i] = this.kind[i] === MODULE ? i : owner;
      this.enter[i] = clock++;
      this.files[i] = this.kind[i] === FILE ? 1 : 0;
      for (const child of this.children[i]) {
        walk(child, this.owner[i]);
        this.files[i] += this.files[child];
        if (this.kind[child] === MODULE || this.hasModuleBelow[child]) this.hasModuleBelow[i] = 1;
      }
      this.leave[i] = clock;
    };
    walk(0, -1);
  }

  inside(node, ancestor) {
    return this.enter[node] >= this.enter[ancestor] && this.enter[node] < this.leave[ancestor];
  }

  label(node) {
    if (node === 0) return data.repository;
    return this.moduleKind[node] === "test" ? this.name[node] + " tests" : this.name[node];
  }
}

/** Box sizes and positions relative to the parent box; dependents sit above what they use. */
class Layout {
  constructor(tree, edges) {
    this.tree = tree;
    this.w = new Float64Array(tree.size);
    this.h = new Float64Array(tree.size);
    this.x = new Float64Array(tree.size);
    this.y = new Float64Array(tree.size);
    this.siblings = new Map();
    const depth = new Int32Array(tree.size);
    for (let i = 1; i < tree.size; i++) depth[i] = depth[tree.parent[i]] + 1;
    for (const [from, to] of edges) {
      let a = from, b = to;
      while (depth[a] > depth[b]) a = tree.parent[a];
      while (depth[b] > depth[a]) b = tree.parent[b];
      if (a === b) continue;
      while (tree.parent[a] !== tree.parent[b]) { a = tree.parent[a]; b = tree.parent[b]; }
      const lca = tree.parent[a];
      if (!this.siblings.has(lca)) this.siblings.set(lca, new Map());
      const out = this.siblings.get(lca);
      if (!out.has(a)) out.set(a, new Set());
      out.get(a).add(b);
    }
    this.place(0);
  }

  rows(node, kids) {
    const tree = this.tree;
    const byName = (a, b) => (tree.kind[a] === FILE) - (tree.kind[b] === FILE)
      || tree.name[a].localeCompare(tree.name[b]);
    const out = this.siblings.get(node);
    if (!out || kids.every(k => tree.kind[k] === FILE)) return [kids.slice().sort(byName)];
    const level = new Map();
    const visit = k => {
      if (level.has(k)) return level.get(k);
      level.set(k, 0);
      let best = 0;
      for (const next of out.get(k) || []) best = Math.max(best, visit(next) + 1);
      level.set(k, best);
      return best;
    };
    kids.forEach(visit);
    const rows = [];
    for (const k of kids) {
      const at = level.get(k);
      (rows[at] = rows[at] || []).push(k);
    }
    return rows.filter(Boolean).reverse().map(row => row.sort(byName));
  }

  place(node) {
    const kids = this.tree.children[node];
    if (!kids.length) {
      this.w[node] = FILE_W;
      this.h[node] = FILE_H;
      return;
    }
    kids.forEach(k => this.place(k));
    let area = 0;
    for (const k of kids) area += (this.w[k] + GAP) * (this.h[k] + GAP);
    const levels = this.rows(node, kids);
    let best = null;
    for (const vertical of [false, true]) {
      for (const stretch of [1.05, 1.5, 2.2, 3.2]) {
        const trial = this.pack(levels, vertical, Math.sqrt(area) * stretch);
        const score = Math.abs(Math.log(trial.w / trial.h / 1.5)) + 0.35 * Math.log(trial.w * trial.h / area);
        if (!best || score < best.score) best = {...trial, score};
      }
    }
    for (const [k, x, y] of best.at) {
      this.x[k] = x + PAD;
      this.y[k] = y + HEAD + PAD;
    }
    this.w[node] = Math.max(best.w + 2 * PAD, FILE_W + 2 * PAD);
    this.h[node] = best.h + HEAD + 2 * PAD;
  }

  /** Packs the levels as rows from the top, or as columns from the left when `vertical`. */
  pack(levels, vertical, limit) {
    const along = k => vertical ? this.h[k] : this.w[k];
    const across = k => vertical ? this.w[k] : this.h[k];
    for (const level of levels) for (const k of level) limit = Math.max(limit, along(k));
    const at = [];
    let line = 0, longest = 0;
    for (const level of levels) {
      let cursor = 0, thickest = 0;
      for (const k of level) {
        if (cursor > 0 && cursor + along(k) > limit) { line += thickest + GAP; cursor = 0; thickest = 0; }
        at.push(vertical ? [k, line, cursor] : [k, cursor, line]);
        cursor += along(k) + GAP;
        thickest = Math.max(thickest, across(k));
        longest = Math.max(longest, cursor - GAP);
      }
      line += thickest + GAP;
    }
    return vertical ? {at, w: line - GAP, h: longest} : {at, w: longest, h: line - GAP};
  }
}

/** Where the person has dragged boxes to, kept between visits under the repository's name. */
class Arrangement {
  constructor(tree) {
    this.tree = tree;
    this.key = "sushi-map:" + data.repository;
    this.dx = new Float64Array(tree.size);
    this.dy = new Float64Array(tree.size);
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem(this.key) || "{}"); } catch (error) { console.warn(error); }
    for (const [path, [x, y]] of Object.entries(saved)) {
      const node = tree.byPath.get(path);
      if (node !== undefined) { this.dx[node] = x; this.dy[node] = y; }
    }
  }

  save() {
    const moved = {};
    for (let i = 0; i < this.tree.size; i++) {
      if (this.dx[i] || this.dy[i]) moved[this.tree.path[i]] = [Math.round(this.dx[i]), Math.round(this.dy[i])];
    }
    try { localStorage.setItem(this.key, JSON.stringify(moved)); } catch (error) { console.warn(error); }
  }

  clear() {
    this.dx.fill(0);
    this.dy.fill(0);
    this.save();
  }
}

const moduleKinds = {};
for (const module of data.modules) moduleKinds[module.node] = module.kind;
const tree = new Tree(data.nodes, moduleKinds);
const moduleOf = new Map(data.modules.map(module => [module.node, module]));
const layout = new Layout(tree, data.includes.concat(data.links));
const arrangement = new Arrangement(tree);

const state = {
  scale: 1, tx: 0, ty: 0, level: "auto", selected: 0, tab: "docs", arrows: false, tests: true,
  unplugged: new Set(), broken: new Set(), dirty: true, frame: 0,
};

const canvas = document.getElementById("canvas");
const context = canvas.getContext("2d");
const $ = id => document.getElementById(id);

function hidden(node) {
  return !state.tests && tree.kind[node] === MODULE && tree.moduleKind[node] === "test";
}

function expanded(node) {
  if (!tree.children[node].length) return false;
  if (node === 0) return true;
  switch (state.level) {
    case "overview": return false;
    case "modules": return tree.kind[node] === FOLDER && !!tree.hasModuleBelow[node];
    case "files": return true;
    default: return layout.w[node] * state.scale > 300 || layout.h[node] * state.scale > 380;
  }
}

function origin(node) {
  let x = 0, y = 0;
  for (let k = node; k > 0; k = tree.parent[k]) {
    x += layout.x[k] + arrangement.dx[k];
    y += layout.y[k] + arrangement.dy[k];
  }
  return [x, y];
}

const repStamp = new Int32Array(tree.size).fill(-1);
const repValue = new Int32Array(tree.size);

/** The deepest box on the way to `node` that is drawn in this frame, or -1 when it is hidden. */
function representative(node) {
  if (repStamp[node] === state.frame) return repValue[node];
  let value;
  if (node === 0) value = 0;
  else if (hidden(node)) value = -1;
  else {
    const up = representative(tree.parent[node]);
    value = up === tree.parent[node] && expanded(up) ? node : up;
  }
  repStamp[node] = state.frame;
  repValue[node] = value;
  return value;
}

const hues = new Map();
function hue(node) {
  let key = tree.owner[node] >= 0 ? tree.parent[tree.owner[node]] : node;
  if (hues.has(key)) return hues.get(key);
  let hash = 7;
  for (const c of tree.path[key]) hash = (hash * 31 + c.charCodeAt(0)) >>> 0;
  hues.set(key, hash % 360);
  return hash % 360;
}

function box(x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  context.beginPath();
  context.roundRect(x, y, w, h, r);
}

function fitText(text, room) {
  if (context.measureText(text).width <= room) return text;
  let keep = Math.floor(text.length * room / context.measureText(text).width);
  return keep < 3 ? "" : text.slice(0, keep - 1) + "…";
}

function drawNode(node, x, y, floor) {
  if (hidden(node)) return;
  let below = floor;
  const s = state.scale;
  const sx = x * s + state.tx, sy = y * s + state.ty;
  const sw = layout.w[node] * s, sh = layout.h[node] * s;
  const open = expanded(node);
  const onScreen = sx < canvas.clientWidth && sy < canvas.clientHeight && sx + sw > 0 && sy + sh > 0;
  if (!onScreen && !open) return;
  if (onScreen && sw > 1.5) {
    const kind = tree.kind[node], h = hue(node);
    context.globalAlpha = state.unplugged.size && [...state.unplugged].some(u => tree.inside(node, u)) ? 0.28 : 1;
    box(sx, sy, sw, sh, (kind === FILE ? 5 : 10) * Math.min(1, s * 2));
    if (kind === FILE) context.fillStyle = "#1a2130";
    else if (open) context.fillStyle = kind === MODULE ? `hsla(${h},38%,16%,0.78)` : `hsla(${h},22%,11%,0.66)`;
    else context.fillStyle = kind === MODULE ? `hsl(${h},42%,24%)` : `hsl(${h},26%,17%)`;
    context.fill();
    context.lineWidth = kind === MODULE ? 1.4 : 0.8;
    context.strokeStyle = kind === FILE ? "#2b3648" : `hsla(${h},55%,55%,${kind === MODULE ? 0.8 : 0.4})`;
    if (tree.moduleKind[node] === "test") context.setLineDash([5, 3]);
    context.stroke();
    context.setLineDash([]);
    if (state.broken.has(node)) { context.lineWidth = 2.6; context.strokeStyle = "#ff5a63"; context.stroke(); }
    if (node === state.selected && node !== 0) { context.lineWidth = 2; context.strokeStyle = "#ffffff"; context.stroke(); }
    const label = tree.label(node);
    if (kind === FILE) {
      const size = Math.min(13, sh * 0.5);
      if (size >= 6) {
        context.font = `${size}px ui-monospace, Consolas, monospace`;
        context.fillStyle = label.endsWith(".md") ? "#9fe3b0" : "#c3cddc";
        context.textAlign = "left";
        context.textBaseline = "middle";
        context.fillText(fitText(label, sw - size), sx + size * 0.6, sy + sh / 2);
      }
    } else if (open) {
      const size = Math.max(10, Math.min(17, HEAD * s * 0.5));
      context.font = `600 ${size}px system-ui, "Segoe UI", sans-serif`;
      context.fillStyle = `hsla(${h},60%,78%,0.95)`;
      context.textAlign = "left";
      context.textBaseline = "top";
      const left = Math.max(sx, 0) + 8, top = Math.min(Math.max(sy + 6, floor), sy + sh - size - 4);
      context.fillText(fitText(label, sx + sw - left - 6), left, top);
      below = top + size + 3;
    } else {
      const size = Math.min(24, sh * 0.3, sw / Math.max(5, label.length) * 1.55);
      if (size >= 6) {
        context.font = `600 ${size}px system-ui, "Segoe UI", sans-serif`;
        context.fillStyle = "#eef2f7";
        context.textAlign = "center";
        context.textBaseline = "middle";
        const sub = size * 0.62, roomy = sub >= 7 && sh > size * 3;
        context.fillText(fitText(label, sw - 8), sx + sw / 2, sy + sh / 2 - (roomy ? sub * 0.8 : 0));
        if (roomy) {
          context.font = `${sub}px system-ui, "Segoe UI", sans-serif`;
          context.fillStyle = "#9aa8bc";
          context.fillText(fitText(tree.files[node] + " files", sw - 8), sx + sw / 2, sy + sh / 2 + size * 0.75);
        }
      }
    }
    context.globalAlpha = 1;
  }
  if (!open) return;
  for (const child of tree.children[node]) {
    drawNode(child, x + layout.x[child] + arrangement.dx[child], y + layout.y[child] + arrangement.dy[child], below);
  }
}

function screenRect(node) {
  const [x, y] = origin(node), s = state.scale;
  return [x * s + state.tx, y * s + state.ty, layout.w[node] * s, layout.h[node] * s];
}

function border(rect, toward) {
  const cx = rect[0] + rect[2] / 2, cy = rect[1] + rect[3] / 2;
  const dx = toward[0] - cx, dy = toward[1] - cy;
  if (!dx && !dy) return [cx, cy];
  const t = Math.min(rect[2] / 2 / Math.abs(dx || 1e-9), rect[3] / 2 / Math.abs(dy || 1e-9));
  return [cx + dx * t, cy + dy * t];
}

function drawArrow(from, to, color, count, alpha) {
  const a = screenRect(from), b = screenRect(to);
  const ca = [a[0] + a[2] / 2, a[1] + a[3] / 2], cb = [b[0] + b[2] / 2, b[1] + b[3] / 2];
  const p = border(a, cb), q = border(b, ca);
  const bend = 0.16, mx = (p[0] + q[0]) / 2 - (q[1] - p[1]) * bend, my = (p[1] + q[1]) / 2 + (q[0] - p[0]) * bend;
  context.globalAlpha = alpha;
  context.strokeStyle = context.fillStyle = color;
  context.lineWidth = Math.min(5, 1 + Math.log2(Math.max(1, count)) * 0.55);
  context.setLineDash(count ? [] : [6, 4]);
  context.beginPath();
  context.moveTo(p[0], p[1]);
  context.quadraticCurveTo(mx, my, q[0], q[1]);
  context.stroke();
  context.setLineDash([]);
  const angle = Math.atan2(q[1] - my, q[0] - mx), head = 7 + context.lineWidth;
  context.beginPath();
  context.moveTo(q[0], q[1]);
  context.lineTo(q[0] - head * Math.cos(angle - 0.42), q[1] - head * Math.sin(angle - 0.42));
  context.lineTo(q[0] - head * Math.cos(angle + 0.42), q[1] - head * Math.sin(angle + 0.42));
  context.closePath();
  context.fill();
  context.globalAlpha = 1;
}

function drawEdges() {
  const chosen = state.selected;
  if (!chosen && !state.arrows) return;
  const found = new Map();
  const add = (from, to, includes) => {
    let color = "#7b8aa3", start = from, end = to;
    if (chosen) {
      const a = tree.inside(from, chosen), b = tree.inside(to, chosen);
      if (a === b) return;
      color = a ? OUT : IN;
      if (a) start = chosen; else end = chosen;
    }
    const p = representative(start), q = representative(end);
    if (p < 0 || q < 0 || p === q || tree.inside(p, q) || tree.inside(q, p)) return;
    const key = p * tree.size + q;
    const entry = found.get(key);
    if (entry) entry.count += includes;
    else found.set(key, {p, q, color, count: includes});
  };
  for (const [from, to] of data.includes) add(from, to, 1);
  for (const [from, to] of data.links) add(from, to, 0);
  let edges = [...found.values()];
  if (edges.length > 1500) edges = edges.sort((a, b) => b.count - a.count).slice(0, 1500);
  for (const edge of edges) drawArrow(edge.p, edge.q, edge.color, edge.count, chosen ? 0.8 : 0.22);
}

function draw() {
  if (state.dirty) {
    state.dirty = false;
    state.frame++;
    const ratio = window.devicePixelRatio || 1;
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (canvas.width !== Math.round(w * ratio) || canvas.height !== Math.round(h * ratio)) {
      canvas.width = Math.round(w * ratio);
      canvas.height = Math.round(h * ratio);
    }
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.clearRect(0, 0, w, h);
    drawNode(0, 0, 0, 6);
    drawEdges();
  }
  requestAnimationFrame(draw);
}

function invalidate() { state.dirty = true; }

function hit(node, x, y, wx, wy) {
  if (hidden(node)) return -1;
  if (expanded(node)) {
    const kids = tree.children[node];
    for (let i = kids.length - 1; i >= 0; i--) {
      const k = kids[i];
      const found = hit(k, x + layout.x[k] + arrangement.dx[k], y + layout.y[k] + arrangement.dy[k], wx, wy);
      if (found >= 0) return found;
    }
  }
  return wx >= x && wy >= y && wx <= x + layout.w[node] && wy <= y + layout.h[node] ? node : -1;
}

function nodeAt(px, py) {
  return hit(0, 0, 0, (px - state.tx) / state.scale, (py - state.ty) / state.scale);
}

let flight = null;
function flyTo(node) {
  const [x, y] = origin(node);
  const w = canvas.clientWidth, h = canvas.clientHeight;
  const scale = Math.min(6, 0.86 * Math.min(w / layout.w[node], h / layout.h[node]));
  const goal = {scale, tx: w / 2 - (x + layout.w[node] / 2) * scale, ty: h / 2 - (y + layout.h[node] / 2) * scale};
  const from = {scale: state.scale, tx: state.tx, ty: state.ty}, began = performance.now();
  const id = flight = {};
  const step = now => {
    if (flight !== id) return;
    const raw = Math.min(1, (now - began) / 420), t = 1 - Math.pow(1 - raw, 3);
    state.scale = from.scale * Math.pow(goal.scale / from.scale, t);
    const u = goal.scale === from.scale ? t : (state.scale - from.scale) / (goal.scale - from.scale);
    state.tx = from.tx + (goal.tx - from.tx) * u;
    state.ty = from.ty + (goal.ty - from.ty) * u;
    invalidate();
    if (raw < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function escapeHtml(text) {
  return text.replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
}

/** Renders the subset of Markdown the repositories' pages use; links into the tree select a node. */
class Markdown {
  constructor(path) { this.folder = path.split("/").slice(0, -1); }

  inline(text) {
    const codes = [];
    let out = escapeHtml(text).replace(/`([^`]+)`/g, (_, code) => `\u0000${codes.push(code) - 1}\u0000`);
    out = out.replace(/!\[([^\]]*)\]\([^)]*\)/g, "$1");
    out = out.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, target) => this.link(label, target));
    out = out.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
    return out.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${codes[i]}</code>`);
  }

  link(label, target) {
    if (/^https?:/.test(target)) return `<a href="${target}" target="_blank" rel="noopener">${label}</a>`;
    const parts = this.folder.slice();
    for (const part of target.split("#")[0].split("/")) {
      if (part === "..") parts.pop();
      else if (part && part !== ".") parts.push(part);
    }
    const node = tree.byPath.get(parts.join("/"));
    return node === undefined ? label : `<a href="#" data-node="${node}">${label}</a>`;
  }

  render(source) {
    const lines = source.replace(/\r/g, "").replace(/<!--[\s\S]*?-->/g, "").split("\n");
    const html = [];
    let i = 0;
    const cells = line => line.trim().replace(/^\||\|$/g, "").split("|").map(c => this.inline(c.trim()));
    while (i < lines.length) {
      const line = lines[i];
      let m;
      if (/^\s*```/.test(line)) {
        const code = [];
        for (i++; i < lines.length && !/^\s*```/.test(lines[i]); i++) code.push(lines[i]);
        i++;
        html.push(`<pre><code>${escapeHtml(code.join("\n"))}</code></pre>`);
      } else if ((m = line.match(/^(#{1,6})\s+(.*)/))) {
        const level = Math.min(4, m[1].length);
        html.push(`<h${level}>${this.inline(m[2].replace(/\s*\{#[^}]*\}\s*$/, ""))}</h${level}>`);
        i++;
      } else if (line.trim().startsWith("|") && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1] || "")) {
        const head = cells(line).map(c => `<th>${c}</th>`).join("");
        const body = [];
        for (i += 2; i < lines.length && lines[i].trim().startsWith("|"); i++) {
          body.push(`<tr>${cells(lines[i]).map(c => `<td>${c}</td>`).join("")}</tr>`);
        }
        html.push(`<table><thead><tr>${head}</tr></thead><tbody>${body.join("")}</tbody></table>`);
      } else if (/^\s*([-*]|\d+\.)\s+/.test(line)) {
        const tag = /^\s*\d/.test(line) ? "ol" : "ul", items = [];
        while (i < lines.length && (/^\s*([-*]|\d+\.)\s+/.test(lines[i]) || (/^\s+\S/.test(lines[i]) && items.length))) {
          const item = lines[i].match(/^\s*(?:[-*]|\d+\.)\s+(.*)/);
          if (item) items.push(item[1]); else items[items.length - 1] += " " + lines[i].trim();
          i++;
        }
        html.push(`<${tag}>${items.map(t => `<li>${this.inline(t)}</li>`).join("")}</${tag}>`);
      } else if (/^>/.test(line)) {
        const quote = [];
        for (; i < lines.length && /^>/.test(lines[i]); i++) quote.push(lines[i].replace(/^>\s?/, ""));
        html.push(`<blockquote>${this.inline(quote.join(" "))}</blockquote>`);
      } else if (!line.trim()) {
        i++;
      } else {
        const text = [];
        for (; i < lines.length && lines[i].trim() && !/^(#{1,6}\s|\s*```|>|\s*([-*]|\d+\.)\s)/.test(lines[i])
               && !(text.length && lines[i].trim().startsWith("|")); i++) text.push(lines[i].trim());
        html.push(`<p>${this.inline(text.join(" "))}</p>`);
      }
    }
    return `<div class="doc">${html.join("\n")}</div>`;
  }
}

function row(node, title, detail, count) {
  return `<button class="row" data-node="${node}">${count ? `<span class="count">${count}</span>` : ""}`
    + `<b>${escapeHtml(title)}</b><small>${escapeHtml(detail)}</small></button>`;
}

function docsHtml(node) {
  const path = tree.path[node];
  if (tree.kind[node] === FILE) {
    if (path in data.documents) return new Markdown(path).render(data.documents[path]);
    return data.briefs[path]
      ? `<div class="doc"><p>${escapeHtml(data.briefs[path])}</p></div>`
      : `<p class="empty">This file has no @brief.</p>`;
  }
  const readme = (path ? path + "/" : "") + "README.md";
  let html = readme in data.documents
    ? new Markdown(readme).render(data.documents[readme])
    : `<p class="empty">No README.md in this folder.</p>`;
  const pages = Object.keys(data.documents)
    .filter(p => p !== readme && (!path || p.startsWith(path + "/"))).sort().slice(0, 200);
  if (pages.length) {
    html += `<div class="pages"><details open><summary>Pages in here (${pages.length})</summary>`
      + pages.map(p => row(tree.byPath.get(p), p.split("/").pop(), p)).join("") + `</details></div>`;
  }
  return html;
}

function relationsHtml(node, outgoing) {
  const groups = new Map();
  const note = (from, to, where, include) => {
    const a = tree.inside(from, node), b = tree.inside(to, node);
    if (a === b || (outgoing ? !a : !b)) return;
    const far = outgoing ? to : from;
    const key = tree.owner[far] >= 0 ? tree.owner[far] : far;
    if (hidden(key)) return;
    const entry = groups.get(key) || {count: 0, where: ""};
    if (include) { entry.count++; if (!entry.where || !entry.where.includes("#")) entry.where = where; }
    else if (!entry.where) entry.where = where;
    groups.set(key, entry);
  };
  for (const [from, to, line] of data.includes) note(from, to, `${tree.path[from]}:${line}  #include`, true);
  for (const [from, to, where] of data.links) note(from, to, where, false);
  if (!groups.size) return `<p class="empty">${outgoing ? "Depends on nothing outside itself." : "Nothing outside uses it."}</p>`;
  return [...groups].sort((a, b) => b[1].count - a[1].count)
    .map(([key, e]) => row(key, tree.path[key], e.where, e.count ? e.count + " includes" : "CMake only")).join("");
}

function problemsHtml() {
  const p = data.problems;
  const section = (title, items) => `<details ${items.length ? "open" : ""}><summary>${title} (${items.length})</summary>`
    + (items.length ? items.slice(0, 400).join("") : `<p class="empty">None.</p>`) + `</details>`;
  return section("Modules that include each other in a circle",
      p.cycles.map(group => row(group[0], group.map(n => tree.label(n)).join("  ↔  "), group.map(n => tree.path[n]).join("   "))))
    + section("Included, but no CMake line declares it",
      p.undeclared.map(([a, b, where]) => row(a, tree.label(a) + "  →  " + tree.label(b), where)))
    + section("Declared in CMake, but nothing includes it",
      p.unused.map(([a, b, where]) => row(a, tree.label(a) + "  →  " + tree.label(b), where)));
}

function renderPanel() {
  const node = state.selected, path = tree.path[node];
  const module = moduleOf.get(node);
  let facts = tree.kind[node] === FILE ? "file" : `${tree.files[node]} files`;
  if (module) facts = `${module.kind} · ${facts} · ${module.targets.join(", ")}`;
  let html = `<h2>${escapeHtml(tree.label(node))}</h2><div class="path">${escapeHtml(path || data.repository)}</div>`
    + `<div class="facts">${escapeHtml(facts)}</div>`;
  if (node) html += `<button id="plug">${state.unplugged.has(node) ? "Plug back in" : "Unplug"}</button>`;
  $("heading").innerHTML = html;
  const plug = $("plug");
  if (plug) plug.onclick = () => {
    if (!state.unplugged.delete(node)) state.unplugged.add(node);
    recount();
  };
  const content = $("content");
  if (state.tab === "docs") content.innerHTML = docsHtml(node);
  else if (state.tab === "problems") content.innerHTML = problemsHtml();
  else content.innerHTML = relationsHtml(node, state.tab === "out");
  content.scrollTop = 0;
}

function recount() {
  state.broken.clear();
  const banner = $("banner");
  if (!state.unplugged.size) {
    banner.hidden = true;
  } else {
    const out = [...state.unplugged];
    const gone = n => out.some(u => tree.inside(n, u));
    const files = new Set();
    let includes = 0, lines = 0;
    for (const [from, to] of data.includes) {
      if (gone(to) && !gone(from) && tree.owner[from] >= 0) {
        includes++;
        files.add(from);
        state.broken.add(tree.owner[from]);
      }
    }
    for (const [from, to] of data.links) {
      if (gone(to) && !gone(from)) { lines++; state.broken.add(from); }
    }
    banner.hidden = false;
    banner.innerHTML = `<b>Unplugged: ${out.map(n => escapeHtml(tree.label(n))).join(", ")}</b><br>`
      + (state.broken.size || files.size
        ? `${state.broken.size} modules still need it: ${includes} includes in ${files.size} files, ${lines} CMake dependencies.`
        : `Nothing else needs it. It comes out clean.`)
      + `<button id="plug-all">Plug all back</button>`;
    $("plug-all").onclick = () => { state.unplugged.clear(); recount(); };
  }
  renderPanel();
  invalidate();
}

function select(node, fly) {
  state.selected = node < 0 ? 0 : node;
  renderPanel();
  if (fly) flyTo(state.selected);
  invalidate();
}

let gesture = null;
canvas.addEventListener("pointerdown", event => {
  flight = null;
  canvas.setPointerCapture(event.pointerId);
  const node = nodeAt(event.offsetX, event.offsetY);
  gesture = {x: event.offsetX, y: event.offsetY, node, moved: false,
             move: node > 0 && !expanded(node) && tree.kind[node] !== FILE || (node > 0 && event.shiftKey)};
  if (node > 0 && expanded(node)) {
    const rect = screenRect(node);
    if (event.offsetY - rect[1] < Math.max(22, HEAD * state.scale)) gesture.move = true;
  }
});
canvas.addEventListener("pointermove", event => {
  if (!gesture) return;
  const dx = event.offsetX - gesture.x, dy = event.offsetY - gesture.y;
  if (!gesture.moved && Math.hypot(dx, dy) < 4) return;
  gesture.moved = true;
  canvas.classList.add("dragging");
  if (gesture.move) {
    arrangement.dx[gesture.node] += dx / state.scale;
    arrangement.dy[gesture.node] += dy / state.scale;
  } else {
    state.tx += dx;
    state.ty += dy;
  }
  gesture.x = event.offsetX;
  gesture.y = event.offsetY;
  invalidate();
});
canvas.addEventListener("pointerup", () => {
  if (gesture && !gesture.moved) select(gesture.node, false);
  else if (gesture && gesture.move) arrangement.save();
  gesture = null;
  canvas.classList.remove("dragging");
});
canvas.addEventListener("dblclick", event => {
  const node = nodeAt(event.offsetX, event.offsetY);
  if (node >= 0) select(node, true);
});
canvas.addEventListener("wheel", event => {
  event.preventDefault();
  flight = null;
  const step = event.deltaMode === 1 ? event.deltaY * 30 : event.deltaY;
  const next = Math.min(8, Math.max(0.002, state.scale * Math.exp(-step * (event.ctrlKey ? 0.01 : 0.0016))));
  state.tx = event.offsetX - (event.offsetX - state.tx) * next / state.scale;
  state.ty = event.offsetY - (event.offsetY - state.ty) * next / state.scale;
  state.scale = next;
  invalidate();
}, {passive: false});

document.addEventListener("click", event => {
  const link = event.target.closest("aside [data-node]");
  if (!link) return;
  event.preventDefault();
  const node = Number(link.dataset.node);
  if (tree.kind[node] === FILE && tree.path[node].endsWith(".md")) state.tab = "docs";
  markTab();
  select(node, true);
});

function markTab() {
  for (const button of document.querySelectorAll("#tabs button")) button.classList.toggle("on", button.dataset.tab === state.tab);
}
for (const button of document.querySelectorAll("#tabs button")) {
  button.onclick = () => { state.tab = button.dataset.tab; markTab(); renderPanel(); };
}
for (const button of document.querySelectorAll("#levels button")) {
  button.onclick = () => {
    state.level = button.dataset.level;
    for (const other of document.querySelectorAll("#levels button")) other.classList.toggle("on", other === button);
    invalidate();
  };
}
$("arrows").onclick = event => { state.arrows = event.target.classList.toggle("on"); invalidate(); };
$("tests").onclick = event => { state.tests = event.target.classList.toggle("on"); renderPanel(); invalidate(); };
$("fit").onclick = () => flyTo(0);
$("reset").onclick = () => { arrangement.clear(); invalidate(); };

const search = $("search"), matches = $("matches");
function updateMatches() {
  const query = search.value.trim().toLowerCase();
  if (!query) { matches.hidden = true; return; }
  const found = [];
  for (let i = 1; i < tree.size; i++) {
    const name = tree.name[i].toLowerCase(), at = name.indexOf(query);
    if (at < 0 && !tree.path[i].toLowerCase().includes(query)) continue;
    const sort = tree.moduleKind[i] === "test" ? 3 : tree.kind[i] === MODULE ? 0 : tree.kind[i] === FOLDER ? 1 : 2;
    const rank = (name === query ? 0 : at === 0 ? 1 : at > 0 ? 2 : 3) * 10 + sort;
    found.push([rank, i]);
  }
  found.sort((a, b) => a[0] - b[0] || tree.path[a[1]].length - tree.path[b[1]].length);
  matches.innerHTML = found.slice(0, 14).map(([, i]) =>
    `<li data-node="${i}">${escapeHtml(tree.name[i])}<small>${escapeHtml(tree.path[i])}</small></li>`).join("");
  matches.hidden = !found.length;
}
function choose(item) {
  matches.hidden = true;
  search.value = "";
  search.blur();
  select(Number(item.dataset.node), true);
}
search.addEventListener("input", updateMatches);
search.addEventListener("keydown", event => {
  if (event.key === "Enter" && matches.firstElementChild && !matches.hidden) choose(matches.firstElementChild);
  if (event.key === "Escape") { matches.hidden = true; search.blur(); }
});
matches.addEventListener("click", event => {
  const item = event.target.closest("li");
  if (item) choose(item);
});
document.addEventListener("keydown", event => {
  if (event.target === search) return;
  if (event.key === "/") { event.preventDefault(); search.focus(); }
  else if (event.key === "f" || event.key === "F") flyTo(0);
  else if (event.key === "Escape") select(0, false);
});

new ResizeObserver(invalidate).observe(canvas);
$("title").textContent = data.repository;
(() => {
  const w = canvas.clientWidth || 1200, h = canvas.clientHeight || 800;
  state.scale = 0.9 * Math.min(w / layout.w[0], h / layout.h[0]);
  state.tx = (w - layout.w[0] * state.scale) / 2;
  state.ty = (h - layout.h[0] * state.scale) / 2;
})();
renderPanel();
requestAnimationFrame(draw);
