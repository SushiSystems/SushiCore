// tree.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

const FOLDER = 0, MODULE = 1, FILE = 2;
/** Matches the path of a folder that holds tests, for a folder no CMake module describes. */
const TEST_PATH = /(^|\/)tests?(\/|$)/;

/** The folder, module and file tree of the repository; node 0 is its root. */
class Tree {
  /** Builds the tree from the page's rows of parent, name and kind, its modules and includes. */
  constructor(repository, rows, modules, includes) {
    this.repository = repository;
    this.size = rows.length;
    this.parent = rows.map(row => row[0]);
    this.name = rows.map(row => row[1]);
    this.kind = rows.map(row => row[2]);
    this.module = new Map(modules.map(module => [module.node, module]));
    this.children = rows.map(() => []);
    rows.forEach((row, i) => { if (row[0] >= 0) this.children[row[0]].push(i); });
    this.path = new Array(this.size);
    this.enter = new Int32Array(this.size);
    this.leave = new Int32Array(this.size);
    this.files = new Int32Array(this.size);
    this.owner = new Int32Array(this.size);
    this.byPath = new Map();
    let clock = 0;
    const walk = i => {
      const up = this.parent[i];
      this.path[i] = up < 0 ? "" : (this.path[up] ? this.path[up] + "/" : "") + this.name[i];
      this.byPath.set(this.path[i], i);
      this.enter[i] = clock++;
      this.files[i] = this.kind[i] === FILE ? 1 : 0;
      for (const child of this.children[i]) {
        walk(child);
        this.files[i] += this.files[child];
      }
      this.leave[i] = clock;
    };
    walk(0);
    this.own(0, -1);
    this.adopt(includes);
    this.own(0, -1);
  }

  /** Gives a node and everything below it the module nearest above, or -1. */
  own(node, owner) {
    this.owner[node] = this.kind[node] === MODULE ? node : owner;
    for (const child of this.children[node]) this.own(child, this.owner[node]);
  }

  /**
   * Makes a node of each folder whose included code no module owns. A repository that declares no
   * module but its tests is `bare`, and every folder holding a file becomes one.
   */
  adopt(includes) {
    const linked = new Set(includes.flatMap(([from, to]) => [from, to]));
    this.bare = [...this.module.values()].every(module => module.kind === "test");
    for (let i = 1; i < this.size; i++) {
      if (this.kind[i] !== FILE || this.owner[i] >= 0 || !(this.bare || linked.has(i))) continue;
      const folder = this.parent[i];
      this.kind[folder] = MODULE;
      const kind = TEST_PATH.test(this.path[folder]) ? "test" : "folder";
      this.module.set(folder, {node: folder, kind, targets: []});
    }
  }

  /** Returns whether a node is *ancestor* or lies below it. */
  inside(node, ancestor) {
    return this.enter[node] >= this.enter[ancestor] && this.enter[node] < this.leave[ancestor];
  }

  /** Returns whether a node belongs to a module that holds only tests. */
  isTest(node) {
    const owner = this.owner[node];
    return owner >= 0 && this.module.get(owner).kind === "test";
  }

  /** Returns the name a node is shown under; a test module outside a folder of tests is called one. */
  label(node) {
    if (node === 0) return this.repository;
    const module = this.module.get(node);
    const isTold = TEST_PATH.test(this.path[node]);
    return module && module.kind === "test" && !isTold ? this.name[node] + " tests" : this.name[node];
  }
}
