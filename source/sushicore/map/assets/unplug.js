// unplug.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Returns what still needs the unplugged nodes: the modules, and how many files, includes and lines. */
function unplugImpact(tree, data, unplugged) {
  const out = [...unplugged];
  const gone = node => out.some(root => tree.inside(node, root));
  const broken = new Set(), files = new Set();
  let includes = 0, lines = 0;
  for (const [from, to] of data.includes) {
    if (gone(to) && !gone(from) && tree.owner[from] >= 0) {
      includes++;
      files.add(from);
      broken.add(tree.owner[from]);
    }
  }
  for (const [from, to] of data.links) {
    if (gone(to) && !gone(from)) {
      lines++;
      broken.add(from);
    }
  }
  return {broken, includes, files: files.size, lines};
}

/** Writes in the banner what is unplugged and what still needs it; `plugAll` undoes it. */
function showImpact(banner, tree, unplugged, impact, plugAll) {
  banner.hidden = !unplugged.size;
  if (!unplugged.size) return;
  const names = [...unplugged].map(node => escapeHtml(tree.label(node))).join(", ");
  const needed = impact.broken.size || impact.files
    ? `${impact.broken.size} modules still need it: ${impact.includes} includes in ${impact.files} files, ${impact.lines} CMake dependencies.`
    : `Nothing else needs it. It comes out clean.`;
  banner.innerHTML = `<b>Unplugged: ${names}</b><br>${needed}<button>Plug all back</button>`;
  banner.querySelector("button").onclick = plugAll;
}

/** Takes modules out of the map for a while and shows what would break. */
class Unplugging {
  /** Works on the state of a screen and writes in the banner. */
  constructor(screen, banner) {
    this.screen = screen;
    this.banner = banner;
  }

  /** Returns what the button of the panel that unplugs is named for. */
  acts() { return {plug: () => this.toggle(this.screen.state.selected)}; }

  /** Unplugs a node or plugs it back in. */
  toggle(node) {
    const {unplugged} = this.screen.state;
    if (!unplugged.delete(node)) unplugged.add(node);
    this.refresh();
  }

  /** Works out what still needs what is out, and shows it. */
  refresh() {
    const {screen} = this, {state} = screen;
    const impact = unplugImpact(screen.tree, screen.data, state.unplugged);
    state.broken = impact.broken;
    showImpact(this.banner, screen.tree, state.unplugged, impact, () => {
      state.unplugged.clear();
      this.refresh();
    });
    if (state.selected) screen.explain();
    screen.render();
  }
}
