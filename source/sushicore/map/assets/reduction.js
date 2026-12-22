// reduction.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Marks each edge whose end a longer path also reaches; member edges and edges inside a cycle stay. */
function markImplied(size, edges) {
  const next = Array.from({length: size}, () => []);
  for (const edge of edges) if (!edge.member) next[edge.source].push(edge.target);
  const component = stronglyConnected(next);
  const count = component.reduce((most, c) => Math.max(most, c + 1), 0);
  const after = Array.from({length: count}, () => new Set());
  for (let at = 0; at < size; at++) {
    for (const to of next[at]) if (component[to] !== component[at]) after[component[at]].add(component[to]);
  }
  const reach = new Array(count);
  const reached = c => {
    if (!reach[c]) {
      reach[c] = new Set();
      for (const d of after[c]) {
        reach[c].add(d);
        for (const e of reached(d)) reach[c].add(e);
      }
    }
    return reach[c];
  };
  for (let c = 0; c < count; c++) reached(c);
  for (const edge of edges) {
    if (edge.member) continue;
    const from = component[edge.source], to = component[edge.target];
    if (from !== to) edge.implied = [...after[from]].some(via => via !== to && reach[via].has(to));
  }
}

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
