// panel.js
// SushiCore - https://github.com/SushiSystems/SushiCore
// Copyright (c) 2026-present Mustafa Garip & Sushi Systems
// Licensed under the Apache License 2.0. See LICENSE.

/** Returns one clickable row of the panel. */
function panelRow(node, title, detail, count) {
  return `<button class="row" data-node="${node}">${count ? `<span class="count">${count}</span>` : ""}`
    + `<b>${escapeHtml(title)}</b><small>${escapeHtml(detail)}</small></button>`;
}

/** The side panel: a node's pages, dependencies, users and findings, or one finding explained. */
class Panel {
  /** Keeps the panel's element and what it reads. */
  constructor(element, tree, data, findings) {
    this.element = element;
    this.tree = tree;
    this.data = data;
    this.findings = findings;
    this.tab = "docs";
  }

  /** Shows a tree node on the current tab, with what a state says about it. */
  show(node, state) {
    const tree = this.tree, module = tree.module.get(node);
    let facts = tree.kind[node] === FILE ? "file" : `${tree.files[node]} files`;
    if (module) facts = [module.kind, facts, module.targets.join(", ")].filter(Boolean).join(" \u00B7 ");
    const label = state.unplugged.has(node) ? "Plug back in" : "Unplug";
    this.write(tree.label(node), tree.path[node] || tree.repository, facts, `<button data-do="focus">Focus</button>`
      + `<button data-do="zoom">Zoom in</button><button data-do="plug">${label}</button>`);
    const found = this.findings.at(node);
    this.element.querySelector(".tabs").hidden = false;
    for (const button of this.element.querySelectorAll("[data-tab]")) {
      button.classList.toggle("on", button.dataset.tab === this.tab);
      if (button.dataset.tab === "findings") button.textContent = `Findings ${found.length || ""}`;
    }
    const content = {
      docs: () => this.docs(node),
      out: () => this.ends(state.selection.ends(true), "Depends on nothing outside itself."),
      in: () => this.ends(state.selection.ends(false), "Nothing uses it."),
      findings: () => found.length ? found.map(one => this.finding(one)).join("") : `<p class="empty">Nothing was found here.</p>`,
    };
    this.fill(content[this.tab]());
  }

  /** Explains one finding: what it is, why it matters, what to do and where it shows. */
  explain(finding) {
    const card = this.findings.card.get(finding.rule), tree = this.tree;
    this.write(card.title, finding.message, card.severity, `<button data-do="copy">Copy for an agent</button>`
      + (finding.accepted ? "" : `<button data-do="accept">Copy an accepting entry</button>`));
    this.element.querySelector(".tabs").hidden = true;
    this.fill((finding.accepted ? `<p><b>Accepted.</b> ${escapeHtml(finding.accepted)}</p>` : "") + `<p>${escapeHtml(card.why)}</p><p><b>What to do.</b> ${escapeHtml(card.remedy)}</p>`
      + `<h4>Modules</h4>` + finding.nodes.map(node =>
        `<button class="row" data-focus="${node}"><b>${escapeHtml(tree.label(node))}</b><small>${escapeHtml(tree.path[node])}</small></button>`).join("")
      + (finding.where.length ? `<h4>Lines</h4>` + finding.where.map(([file, line]) =>
        `<button class="row" data-node="${file}"><b>${escapeHtml(tree.name[file])}:${line}</b><small>${escapeHtml(tree.path[file])}</small></button>`).join("") : ""));
  }

  /** Opens the panel under a heading with buttons. */
  write(title, path, facts, buttons) {
    this.element.hidden = false;
    this.element.querySelector(".heading").innerHTML = `<h2>${escapeHtml(title)}</h2><div class="path">${escapeHtml(path)}</div>`
      + `<div class="facts">${escapeHtml(facts)}</div>${buttons}`;
  }

  /** Puts the content of the panel in place, read from its top. */
  fill(html) {
    const content = this.element.querySelector(".content");
    content.innerHTML = html;
    content.scrollTop = 0;
  }

  /** Hides the panel, leaving the view the whole window. */
  hide() { this.element.hidden = true; }

  /** Returns how much of the window's width the panel covers. */
  width() { return this.element.offsetWidth; }

  /** Returns one finding as a row that lights it on the map. */
  finding(one) {
    return `<button class="row" data-finding="${this.findings.all.indexOf(one)}"><b>${escapeHtml(this.findings.card.get(one.rule).title)}</b>`
      + `<small>${escapeHtml(one.message)}</small></button>`;
  }

  /** Returns the far ends of a side as rows, or what to say when there are none. */
  ends(rows, none) {
    if (!rows.length) return `<p class="empty">${none}</p>`;
    return rows.map(({node, count, where}) =>
      panelRow(node, this.tree.path[node], where, count ? count + " includes" : "CMake only")).join("");
  }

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
}
