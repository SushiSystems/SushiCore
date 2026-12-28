// map_scene.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** What the board reads of one moment: how each node is filled, rimmed, marked and dimmed. */
class MapScene {
  /** Reads the state of the page; `parts` are the outline, the blocks, the graph and the findings. */
  constructor(tree, parts, state) {
    Object.assign(this, parts);
    this.tree = tree;
    this.selected = state.selected > 0 ? this.outline.stands[state.selected] : -1;
    this.unplugged = state.unplugged;
    this.broken = state.broken;
    this.spotlight = state.spotlight;
    this.relations = state.relations;
    this.named = new Set(state.spotlight.flatMap(finding => finding.nodes));
  }

  /** Returns how strongly a closed node is drawn: fully when lit or when nothing is. */
  strength(node) {
    if (this.unplugged.has(node)) return 0.25;
    if (this.relations) return this.touched(node) ? 1 : 0.22;
    if (this.named.size) return this.named.has(node) ? 1 : 0.25;
    return 1;
  }

  /** Returns whether a node is the active one, inside it, or an edge away from it. */
  touched(node) {
    const {node: active, out, in: users} = this.relations;
    return this.tree.inside(node, active) || out.has(node) || users.has(node);
  }

  /** Returns the fill of a closed node: its side of the active one, else how much rests on it. */
  fill(node) {
    if (this.relations && !this.tree.inside(node, this.relations.node)) {
      if (this.relations.out.has(node)) return "#1f5790";
      if (this.relations.in.has(node)) return "#8a4220";
    }
    if (this.tree.kind[node] === MODULE) return weightFill(this.graph.weight(node));
    return this.outline.children.get(node).length ? INK.quiet : INK.file;
  }

  /** Returns the colour of the rim that singles a node out, or an empty string. */
  rim(node) {
    if (node === this.selected) return INK.focus;
    if (this.broken.has(node)) return INK.violation;
    if (this.named.has(node)) return INK[this.findings.worst(this.spotlight.filter(f => f.nodes.includes(node)))];
    return "";
  }

  /** Returns the severity a closed node is marked with, or an empty string. */
  mark(node) {
    return this.tree.kind[node] === MODULE ? this.findings.worst(this.findings.at(node)) : "";
  }

  /** Returns what an open node says it holds. */
  count(node) {
    const modules = this.blocks.modules().filter(one => one !== node && this.tree.inside(one, node)).length;
    const of = (count, one) => `${count} ${one}${count === 1 ? "" : "s"}`;
    return modules ? of(modules, "module") : of(this.tree.files[node], "file");
  }
}
