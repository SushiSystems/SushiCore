// panel.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Returns one clickable row of the panel. */
function panelRow(node, title, detail, count) {
  return `<button class="row" data-node="${node}">${count ? `<span class="count">${count}</span>` : ""}`
    + `<b>${escapeHtml(title)}</b><small>${escapeHtml(detail)}</small></button>`;
}

/** The side panel: a node's pages, its dependencies and users, and the repository's problems. */
class Panel {
  /** Keeps the panel's element and what it reads. */
  constructor(element, tree, data) {
    this.element = element;
    this.tree = tree;
    this.data = data;
    this.tab = "docs";
  }

  /** Shows a tree node on the current tab; `shows` says whether a node is on the map at all. */
  show(node, unplugged, shows) {
    const tree = this.tree, path = tree.path[node], module = tree.module.get(node);
    let facts = tree.kind[node] === FILE ? "file" : `${tree.files[node]} files`;
    if (module) facts = [module.kind, facts, module.targets.join(", ")].filter(Boolean).join(" · ");
    this.element.hidden = false;
    this.element.querySelector(".heading").innerHTML =
      `<h2>${escapeHtml(tree.label(node))}</h2><div class="path">${escapeHtml(path || tree.repository)}</div>`
      + `<div class="facts">${escapeHtml(facts)}</div>`
      + (node ? `<button data-do="zoom">Zoom in</button>`
        + `<button data-do="plug">${unplugged.has(node) ? "Plug back in" : "Unplug"}</button>` : "");
    for (const button of this.element.querySelectorAll("[data-tab]")) {
      button.classList.toggle("on", button.dataset.tab === this.tab);
    }
    const content = this.element.querySelector(".content");
    if (this.tab === "docs") content.innerHTML = this.docs(node);
    else if (this.tab === "problems") content.innerHTML = this.problems();
    else content.innerHTML = this.relations(node, this.tab === "out", shows);
    content.scrollTop = 0;
  }

  /** Hides the panel, leaving the graph the whole window. */
  hide() { this.element.hidden = true; }

  /** Returns whether the panel is open. */
  isOpen() { return !this.element.hidden; }

  /** Returns how much of the window's width the panel covers. */
  width() { return this.element.offsetWidth; }

  /** Returns the README of a folder and the pages below it, or a file's page or brief. */
  docs(node) {
    const tree = this.tree, data = this.data, path = tree.path[node];
    if (tree.kind[node] === FILE) {
      if (path in data.documents) return new Markdown(tree, path).render(data.documents[path]);
      return data.briefs[path]
        ? `<div class="doc"><p>${escapeHtml(data.briefs[path])}</p></div>`
        : `<p class="empty">This file has no @brief.</p>`;
    }
    const readme = (path ? path + "/" : "") + "README.md";
    let html = readme in data.documents
      ? new Markdown(tree, readme).render(data.documents[readme])
      : `<p class="empty">No README.md in this folder.</p>`;
    const pages = Object.keys(data.documents)
      .filter(p => p !== readme && (!path || p.startsWith(path + "/"))).sort().slice(0, 200);
    if (pages.length) {
      html += `<div class="pages"><details open><summary>Pages in here (${pages.length})</summary>`
        + pages.map(p => panelRow(tree.byPath.get(p), p.split("/").pop(), p)).join("") + `</details></div>`;
    }
    return html;
  }

  /** Returns the modules a node depends on, or the ones that use it, the most included first. */
  relations(node, outgoing, shows) {
    const tree = this.tree, groups = new Map();
    const note = (from, to, where, include) => {
      const a = tree.inside(from, node), b = tree.inside(to, node);
      if (a === b || (outgoing ? !a : !b)) return;
      const far = outgoing ? to : from;
      const key = tree.owner[far] >= 0 ? tree.owner[far] : far;
      if (!shows(key)) return;
      const entry = groups.get(key) || {count: 0, where: ""};
      if (include) { entry.count++; if (!entry.where || !entry.where.includes("#")) entry.where = where; }
      else if (!entry.where) entry.where = where;
      groups.set(key, entry);
    };
    for (const [from, to, line] of this.data.includes) note(from, to, `${tree.path[from]}:${line}  #include`, true);
    for (const [from, to, where] of this.data.links) note(from, to, where, false);
    if (!groups.size) {
      return `<p class="empty">${outgoing ? "Depends on nothing outside itself." : "Nothing outside uses it."}</p>`;
    }
    return [...groups].sort((a, b) => b[1].count - a[1].count)
      .map(([key, e]) => panelRow(key, tree.path[key], e.where, e.count ? e.count + " includes" : "CMake only")).join("");
  }

  /** Returns the repository's cycles, undeclared includes and unused dependencies. */
  problems() {
    const tree = this.tree, p = this.data.problems;
    const section = (title, items) => `<details ${items.length ? "open" : ""}><summary>${title} (${items.length})</summary>`
      + (items.length ? items.slice(0, 400).join("") : `<p class="empty">None.</p>`) + `</details>`;
    return section("Modules that include each other in a circle",
        p.cycles.map(group => panelRow(group[0], group.map(n => tree.label(n)).join("  ↔  "), group.map(n => tree.path[n]).join("   "))))
      + section("Included, but no CMake line declares it",
        p.undeclared.map(([a, b, where]) => panelRow(a, tree.label(a) + "  →  " + tree.label(b), where)))
      + section("Declared in CMake, but nothing includes it",
        p.unused.map(([a, b, where]) => panelRow(a, tree.label(a) + "  →  " + tree.label(b), where)));
  }
}
