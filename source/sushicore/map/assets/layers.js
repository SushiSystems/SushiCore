// layers.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Returns for each node the number of its strongly connected component, without recursion. */
function stronglyConnected(next) {
  const size = next.length;
  const order = new Int32Array(size).fill(-1), low = new Int32Array(size), result = new Int32Array(size).fill(-1);
  const stack = [];
  let clock = 0, count = 0;
  for (let start = 0; start < size; start++) {
    if (order[start] >= 0) continue;
    const work = [[start, 0]];
    order[start] = low[start] = clock++;
    stack.push(start);
    while (work.length) {
      const top = work[work.length - 1], at = top[0];
      if (top[1] < next[at].length) {
        const to = next[at][top[1]++];
        if (order[to] < 0) {
          order[to] = low[to] = clock++;
          stack.push(to);
          work.push([to, 0]);
        } else if (result[to] < 0) {
          low[at] = Math.min(low[at], order[to]);
        }
        continue;
      }
      work.pop();
      if (work.length) {
        const up = work[work.length - 1][0];
        low[up] = Math.min(low[up], low[at]);
      }
      if (low[at] === order[at]) {
        let member;
        do { member = stack.pop(); result[member] = count; } while (member !== at);
        count++;
      }
    }
  }
  return result;
}

/**
 * Returns the height of each node above what it depends on: 0 for one that uses no other of the
 * nodes, and always more than the height of what it uses. The members of a circle share a height,
 * and a node with no edge at all gets -1.
 */
function heightsOf(nodes, pairs) {
  const index = new Map(nodes.map((node, i) => [node, i]));
  const next = nodes.map(() => []), joined = new Set();
  for (const [from, to] of pairs) {
    next[index.get(from)].push(index.get(to));
    joined.add(from).add(to);
  }
  const component = stronglyConnected(next), count = Math.max(-1, ...component) + 1;
  const after = Array.from({length: count}, () => new Set());
  next.forEach((targets, at) => {
    for (const to of targets) if (component[to] !== component[at]) after[component[at]].add(component[to]);
  });
  const heights = new Array(count).fill(0);
  // Tarjan's algorithm numbers a component after every component it reaches.
  for (let c = 0; c < count; c++) for (const to of after[c]) heights[c] = Math.max(heights[c], heights[to] + 1);
  return new Map(nodes.map((node, i) => [node, joined.has(node) ? heights[component[i]] : -1]));
}

/** Returns for each drawn node the pairs of its children that an edge joins somewhere below them. */
function siblingPairs(outline, edges) {
  const {parent, depth, stands} = outline, size = outline.tree.size;
  const pairs = new Map(), seen = new Set();
  for (const [from, to] of edges) {
    let a = stands[from], b = stands[to];
    if (a < 0 || b < 0) continue;
    while (depth.get(a) > depth.get(b)) a = parent.get(a);
    while (depth.get(b) > depth.get(a)) b = parent.get(b);
    if (a === b) continue;
    while (parent.get(a) !== parent.get(b)) {
      a = parent.get(a);
      b = parent.get(b);
    }
    const key = a * size + b;
    if (seen.has(key)) continue;
    seen.add(key);
    const holder = parent.get(a);
    if (!pairs.has(holder)) pairs.set(holder, []);
    pairs.get(holder).push([a, b]);
  }
  return pairs;
}

/** Orders the children of a drawn node so that a user comes before what it uses. */
class ReadingOrder {
  /** Reads the edges between siblings; `tiers` lists the declared tier folders, the highest first. */
  constructor(outline, edges, tiers) {
    this.outline = outline;
    this.pairs = siblingPairs(outline, edges);
    this.tiers = new Map(tiers.map((node, i) => [node, tiers.length - i]));
  }

  /** Returns the children of a node, the declared tiers in their order and the others by height. */
  children(node) {
    const children = this.outline.children.get(node);
    const heights = heightsOf(children, this.pairs.get(node) || []);
    const height = child => this.tiers.get(child) || heights.get(child);
    const label = child => this.outline.label.get(child);
    return children.slice().sort((a, b) => height(b) - height(a) || label(a).localeCompare(label(b)));
  }

  /** Returns every module below a node in the order they are read. */
  modules(node = 0) {
    const {kind} = this.outline.tree;
    return this.children(node).flatMap(child => kind[child] === FILE ? []
      : [...(kind[child] === MODULE ? [child] : []), ...this.modules(child)]);
  }
}
